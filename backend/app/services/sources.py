from sqlalchemy import delete
from sqlalchemy.orm import Session

from ..models import ActivityLog, DailyActivity, Skill, SolvedTopic
from .scoring import recompute_user


def purge_source(db: Session, user_id: int, source: str) -> None:
    """Forget everything that came from one source, e.g. when a user unlinks or switches account."""
    db.execute(delete(ActivityLog).where(ActivityLog.user_id == user_id, ActivityLog.source == source))
    db.execute(delete(DailyActivity).where(DailyActivity.user_id == user_id, DailyActivity.source == source))
    if source == "leetcode":
        db.execute(delete(SolvedTopic).where(SolvedTopic.user_id == user_id))
    # Skills that this source created go too; any still backed by other activity come back on recompute.
    db.execute(delete(Skill).where(Skill.user_id == user_id, Skill.source == source))
    db.flush()
    recompute_user(db, user_id)
