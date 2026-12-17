"""Linking GitHub and LeetCode. Usernames are never typed in and trusted: GitHub is proven by OAuth,
LeetCode by a one-time code placed in the user's own profile."""
import secrets
from datetime import timedelta
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..crypto import encrypt
from ..database import get_db
from ..deps import get_current_user
from ..models import User, utcnow
from ..ratelimit import check
from ..schemas import LeetcodeStartIn, UserOut
from ..security import create_state, read_state
from ..services import github_oauth, leetcode
from ..services.github import SyncError
from ..services.sources import purge_source

router = APIRouter(prefix="/integrations", tags=["integrations"])


# ---------- GitHub ----------

@router.get("/github/authorize")
def github_authorize(user: User = Depends(get_current_user)):
    if not settings.github_enabled:
        raise HTTPException(503, "GitHub connection isn't set up on this server (GITHUB_CLIENT_ID / GITHUB_CLIENT_SECRET).")
    return {"url": github_oauth.authorize_url(create_state(user.id, "github"))}


def _settings_redirect(status: str, reason: str | None = None) -> RedirectResponse:
    url = f"{settings.base_url.rstrip('/')}/settings?github={status}"
    if reason:
        url += f"&reason={quote(reason)}"
    return RedirectResponse(url, status_code=303)


@router.get("/github/callback", include_in_schema=False)
def github_callback(code: str = "", state: str = "", error: str = "", db: Session = Depends(get_db)):
    if error:
        return _settings_redirect("error", "GitHub sign-in was cancelled.")
    user_id = read_state(state, "github")
    user = db.get(User, user_id) if user_id else None
    if not user or not code:
        return _settings_redirect("error", "That sign-in link expired. Start again from Settings.")
    try:
        token = github_oauth.exchange_code(code)
        gid, login = github_oauth.fetch_identity(token)
    except github_oauth.OAuthError as e:
        return _settings_redirect("error", str(e))

    if db.scalar(select(User.id).where(User.github_id == gid, User.id != user.id)):
        return _settings_redirect("error", "That GitHub account is already connected to another Skill Sentinel account.")
    if user.github_id and user.github_id != gid:
        purge_source(db, user.id, "github")  # switching accounts: don't mix two people's history
    user.github_id, user.github_username, user.github_token_enc = gid, login, encrypt(token)
    db.commit()
    return _settings_redirect("connected")


@router.delete("/github", response_model=UserOut)
def github_disconnect(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.github_id = user.github_username = user.github_token_enc = None
    db.commit()
    purge_source(db, user.id, "github")
    db.commit()
    return UserOut.from_user(user)


# ---------- LeetCode ----------

def _leetcode_taken(db: Session, username: str, me: int) -> bool:
    return bool(db.scalar(select(User.id).where(func.lower(User.leetcode_username) == username.lower(),
                                                User.leetcode_verified.is_(True), User.id != me)))


@router.post("/leetcode/start", response_model=UserOut)
def leetcode_start(body: LeetcodeStartIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    check(f"lc-start:{user.id}", 20, 3600)
    if _leetcode_taken(db, body.username, user.id):
        raise HTTPException(409, "That LeetCode account is already connected to another Skill Sentinel account.")
    user.leetcode_pending_username = body.username
    user.leetcode_verify_code = "sentinel-" + secrets.token_hex(4)
    user.leetcode_verify_expires = utcnow() + timedelta(minutes=30)
    db.commit()
    return UserOut.from_user(user)


@router.post("/leetcode/verify", response_model=UserOut)
def leetcode_verify(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    check(f"lc-verify:{user.id}", 15, 3600)
    if not (user.leetcode_pending_username and user.leetcode_verify_code and user.leetcode_verify_expires
            and user.leetcode_verify_expires > utcnow()):
        raise HTTPException(400, "Your verification code expired. Start again to get a new one.")
    username = user.leetcode_pending_username
    try:
        about = leetcode.fetch_about_me(username)
    except SyncError as e:
        raise HTTPException(400, str(e))
    if user.leetcode_verify_code.lower() not in about.lower():
        raise HTTPException(400, "We couldn't find the code in your LeetCode summary yet. Add it under Edit Profile, "
                                 "Summary, save, wait a moment, then try again.")
    if _leetcode_taken(db, username, user.id):
        raise HTTPException(409, "That LeetCode account is already connected to another Skill Sentinel account.")
    if user.leetcode_username and user.leetcode_username.lower() != username.lower():
        purge_source(db, user.id, "leetcode")
        user.leetcode_stats = None
    user.leetcode_username, user.leetcode_verified = username, True
    user.leetcode_pending_username = user.leetcode_verify_code = user.leetcode_verify_expires = None
    db.commit()
    return UserOut.from_user(user)


@router.delete("/leetcode", response_model=UserOut)
def leetcode_disconnect(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.leetcode_username = user.leetcode_stats = None
    user.leetcode_verified = False
    user.leetcode_pending_username = user.leetcode_verify_code = user.leetcode_verify_expires = None
    db.commit()
    purge_source(db, user.id, "leetcode")
    db.commit()
    return UserOut.from_user(user)
