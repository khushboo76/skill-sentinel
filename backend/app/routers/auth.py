import re
import secrets
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from sqlalchemy import delete, func, or_, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..models import AuthToken, User, utcnow
from ..ratelimit import check, client_ip
from ..schemas import (AuthOut, ChangePasswordIn, EmailIn, GoogleIn, LoginIn, MessageOut, ResetIn,
                       SignupIn, TokenIn, UserOut)
from ..security import (DUMMY_HASH, create_session_token, hash_password, hash_token, new_secret_token,
                        validate_password, verify_password)
from ..services import email as mail
from ..services import google

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session(response: Response, user: User) -> None:
    response.set_cookie(settings.session_cookie_name, create_session_token(user.id, user.token_version),
                        max_age=settings.session_days * 86400, httponly=True, samesite="lax",
                        secure=settings.secure_cookies, path="/")


def _clear_session(response: Response) -> None:
    response.delete_cookie(settings.session_cookie_name, path="/", httponly=True, samesite="lax", secure=settings.secure_cookies)


def issue_token(db: Session, user: User, kind: str, hours: int) -> str:
    db.execute(delete(AuthToken).where(AuthToken.user_id == user.id, AuthToken.kind == kind, AuthToken.used_at.is_(None)))
    raw = new_secret_token()
    db.add(AuthToken(user_id=user.id, kind=kind, token_hash=hash_token(raw), expires_at=utcnow() + timedelta(hours=hours)))
    db.commit()
    return raw


def find_token(db: Session, raw: str, kind: str) -> Optional[AuthToken]:
    t = db.scalar(select(AuthToken).where(AuthToken.token_hash == hash_token(raw), AuthToken.kind == kind))
    return t if t and not t.used_at and t.expires_at > utcnow() else None


@router.get("/config")
def public_config():
    """What the login page needs to know about this server."""
    return {"google_client_id": settings.google_client_id or None, "github_enabled": settings.github_enabled,
            "require_email_verification": settings.require_email_verification}


@router.post("/signup", response_model=AuthOut, status_code=201)
def signup(body: SignupIn, request: Request, response: Response, bg: BackgroundTasks, db: Session = Depends(get_db)):
    check(f"signup:{client_ip(request)}", 10, 3600)
    taken = db.scalar(select(User).where(or_(func.lower(User.username) == body.username.lower(),
                                             func.lower(User.email) == str(body.email).lower())))
    if taken:
        raise HTTPException(409, "That username or email is already registered")
    user = User(username=body.username, email=str(body.email).lower(), hashed_password=hash_password(body.password))
    db.add(user)
    db.commit()
    bg.add_task(mail.send_verification, user.email, issue_token(db, user, "verify", 24))
    if settings.require_email_verification:
        return AuthOut(verification_required=True)
    _set_session(response, user)
    return AuthOut(user=UserOut.from_user(user))


@router.post("/login", response_model=AuthOut)
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    ident, ip = body.username.strip().lower(), client_ip(request)
    check(f"login:{ip}:{ident}", 8, 600)
    check(f"login-ip:{ip}", 40, 600)
    user = db.scalar(select(User).where(or_(func.lower(User.username) == ident, func.lower(User.email) == ident)))
    usable = bool(user and user.has_password)
    ok = verify_password(body.password, user.hashed_password if usable else DUMMY_HASH) and usable
    if not ok:
        raise HTTPException(401, "Incorrect username or password")
    if settings.require_email_verification and not user.email_verified:
        raise HTTPException(403, "Verify your email before signing in. Check your inbox, or ask for a new link.")
    _set_session(response, user)
    return AuthOut(user=UserOut.from_user(user))


@router.post("/logout", status_code=204)
def logout():
    resp = Response(status_code=204)
    _clear_session(resp)
    return resp


@router.get("/me", response_model=UserOut)
def me(response: Response, user: User = Depends(get_current_user)):
    # Refresh the cookie whenever the app opens or refreshes the user profile.
    # This gives active users a rolling session without creating a never-expiring
    # authentication cookie.
    _set_session(response, user)
    return UserOut.from_user(user)


@router.post("/forgot-password", response_model=MessageOut, status_code=202)
def forgot_password(body: EmailIn, request: Request, bg: BackgroundTasks, db: Session = Depends(get_db)):
    addr = str(body.email).lower()
    check(f"forgot:{client_ip(request)}", 10, 3600)
    check(f"forgot-email:{addr}", 3, 3600)
    user = db.scalar(select(User).where(func.lower(User.email) == addr))
    if user:
        bg.add_task(mail.send_password_reset, user.email, issue_token(db, user, "reset", 1))
    # Same answer whether or not the account exists.
    return MessageOut(message="If that email has an account, a reset link is on its way.")


@router.post("/reset-password", response_model=MessageOut)
def reset_password(body: ResetIn, request: Request, bg: BackgroundTasks, db: Session = Depends(get_db)):
    check(f"reset:{client_ip(request)}", 20, 3600)
    token = find_token(db, body.token, "reset")
    user = db.get(User, token.user_id) if token else None
    if not user:
        raise HTTPException(400, "This reset link is invalid or has expired. Request a new one.")
    try:
        validate_password(body.password, (user.username, user.email))
    except ValueError as e:
        raise HTTPException(422, str(e))
    token.used_at = utcnow()
    user.hashed_password, user.has_password = hash_password(body.password), True
    user.email_verified = True  # they received the email, so the address is theirs
    user.token_version += 1  # signs out every other session
    db.commit()
    bg.add_task(mail.send_password_changed, user.email)
    return MessageOut(message="Password updated. You can sign in now.")


@router.post("/verify-email", response_model=MessageOut)
def verify_email(body: TokenIn, db: Session = Depends(get_db)):
    token = find_token(db, body.token, "verify")
    user = db.get(User, token.user_id) if token else None
    if not user:
        raise HTTPException(400, "This verification link is invalid or has expired. Request a new one.")
    token.used_at = utcnow()
    user.email_verified = True
    db.commit()
    return MessageOut(message="Email verified.")


@router.post("/resend-verification", response_model=MessageOut, status_code=202)
def resend_verification(body: EmailIn, request: Request, bg: BackgroundTasks, db: Session = Depends(get_db)):
    addr = str(body.email).lower()
    check(f"resend:{client_ip(request)}", 10, 3600)
    check(f"resend-email:{addr}", 3, 3600)
    user = db.scalar(select(User).where(func.lower(User.email) == addr))
    if user and not user.email_verified:
        bg.add_task(mail.send_verification, user.email, issue_token(db, user, "verify", 24))
    return MessageOut(message="If that account needs verifying, a new link is on its way.")


def _unique_username(db: Session, email: str) -> str:
    base = re.sub(r"[^A-Za-z0-9_.-]", "", email.split("@")[0])[:40] or "user"
    if len(base) < 3:
        base = f"user{base}"
    name, n = base, 1
    while db.scalar(select(User.id).where(func.lower(User.username) == name.lower())):
        n += 1
        name = f"{base}{n}"
    return name


@router.post("/google", response_model=AuthOut)
def google_sign_in(body: GoogleIn, request: Request, response: Response, db: Session = Depends(get_db)):
    check(f"google:{client_ip(request)}", 30, 600)
    try:
        info = google.verify_credential(body.credential)
    except google.GoogleAuthError as e:
        raise HTTPException(401, str(e))

    user = db.scalar(select(User).where(User.google_sub == info["sub"]))
    if not user:
        user = db.scalar(select(User).where(func.lower(User.email) == info["email"]))
        if user:
            # Link to the existing account. If its email was never verified, someone else may have
            # registered it first, so their password is cancelled before the real owner gets in.
            if not user.email_verified:
                user.hashed_password, user.has_password = hash_password(secrets.token_urlsafe(24) + "a1"), False
                user.token_version += 1
            user.google_sub = info["sub"]
        else:
            user = User(username=_unique_username(db, info["email"]), email=info["email"], google_sub=info["sub"],
                        hashed_password=hash_password(secrets.token_urlsafe(24) + "a1"), has_password=False)
            db.add(user)
    user.email_verified = True
    db.commit()
    _set_session(response, user)
    return AuthOut(user=UserOut.from_user(user))


@router.post("/change-password", response_model=MessageOut)
def change_password(body: ChangePasswordIn, request: Request, response: Response, bg: BackgroundTasks,
                    user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    check(f"change-pw:{user.id}", 10, 3600)
    if user.has_password and not (body.current_password and verify_password(body.current_password, user.hashed_password)):
        raise HTTPException(400, "Your current password is incorrect")
    try:
        validate_password(body.new_password, (user.username, user.email))
    except ValueError as e:
        raise HTTPException(422, str(e))
    user.hashed_password, user.has_password = hash_password(body.new_password), True
    user.token_version += 1
    db.commit()
    _set_session(response, user)  # keep this device signed in; every other session ends
    bg.add_task(mail.send_password_changed, user.email)
    return MessageOut(message="Password changed. Other devices were signed out.")
