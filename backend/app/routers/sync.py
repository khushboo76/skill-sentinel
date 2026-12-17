import json
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import delete
from sqlalchemy.orm import Session

from ..crypto import decrypt
from ..database import SessionLocal, get_db
from ..deps import get_current_user
from ..models import ActivityLog, DailyActivity, SolvedTopic, User, utcnow
from ..schemas import SyncStatusOut
from ..services import github, leetcode
from ..services.github import SyncError
from ..services.scoring import recompute_user

log = logging.getLogger(__name__)
router = APIRouter(prefix="/sync", tags=["sync"])
LABEL = {"github": "GitHub", "leetcode": "LeetCode"}


def _status(user: User) -> SyncStatusOut:
    return SyncStatusOut(status=user.sync_status, last_sync_at=user.last_sync_at, error=user.sync_error)


def _replace_logs(db: Session, user: User, source: str, activities: list[dict]) -> None:
    # Fetch first, replace second: a failed fetch never wipes existing data.
    db.execute(delete(ActivityLog).where(ActivityLog.user_id == user.id, ActivityLog.source == source))
    db.add_all(ActivityLog(user_id=user.id, source=source, **a) for a in activities)


def _replace_daily(db: Session, user: User, source: str, calendar: list) -> None:
    db.execute(delete(DailyActivity).where(DailyActivity.user_id == user.id, DailyActivity.source == source))
    db.add_all(DailyActivity(user_id=user.id, source=source, day=d, count=n) for d, n in calendar)


def run_sync(user_id: int, targets: list[str]) -> None:
    db = SessionLocal()
    try:
        user = db.get(User, user_id)
        errors, notes, ok = [], [], 0
        for target in targets:
            try:
                if target == "github":
                    token = decrypt(user.github_token_enc) if user.github_token_enc else None
                    acts, calendar, note = github.fetch_activity(user.github_username, token)
                    if note:
                        notes.append(note)
                else:
                    res = leetcode.fetch_activity(user.leetcode_username)
                    acts, calendar = res["activities"], res["calendar"]
                    if res["note"]:
                        notes.append(res["note"])
                    user.leetcode_stats = json.dumps(res["stats"])
                    db.execute(delete(SolvedTopic).where(SolvedTopic.user_id == user.id))
                    db.add_all(SolvedTopic(user_id=user.id, skill_name=n, solved=c) for n, c in res["topics"].items())
                _replace_logs(db, user, target, acts)
                _replace_daily(db, user, target, calendar)
                db.commit()
                ok += 1
            except SyncError as e:
                db.rollback()
                errors.append(str(e))
            except Exception:
                db.rollback()
                log.exception("%s sync failed", target)
                errors.append(f"{LABEL[target]} sync failed unexpectedly. Check the backend log.")
        if ok:
            recompute_user(db, user_id)
            user.last_sync_at = utcnow()
        user.sync_status = "failed" if errors else "idle"
        user.sync_error = " ".join(errors + notes) or None
        db.commit()
    finally:
        db.close()


def _start(targets: list[str], bg: BackgroundTasks, db: Session, user: User) -> SyncStatusOut:
    linked = {"github": bool(user.github_id), "leetcode": bool(user.leetcode_verified)}
    targets = [t for t in targets if linked[t]]
    if not targets:
        raise HTTPException(400, "Connect GitHub or verify your LeetCode account in Settings first")
    if user.sync_status != "running":
        user.sync_status, user.sync_error = "running", None
        db.commit()
        bg.add_task(run_sync, user.id, targets)
    return _status(user)


def _require(user: User, target: str) -> None:
    if target == "github" and not user.github_id:
        raise HTTPException(400, "Connect your GitHub account in Settings first")
    if target == "leetcode" and not user.leetcode_verified:
        raise HTTPException(400, "Verify your LeetCode account in Settings first")


@router.post("/github", response_model=SyncStatusOut)
def sync_github(bg: BackgroundTasks, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require(user, "github")
    return _start(["github"], bg, db, user)


@router.post("/leetcode", response_model=SyncStatusOut)
def sync_leetcode(bg: BackgroundTasks, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _require(user, "leetcode")
    return _start(["leetcode"], bg, db, user)


@router.post("/all", response_model=SyncStatusOut)
def sync_all(bg: BackgroundTasks, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _start(["github", "leetcode"], bg, db, user)


@router.get("/status", response_model=SyncStatusOut)
def sync_status(user: User = Depends(get_current_user)):
    return _status(user)
