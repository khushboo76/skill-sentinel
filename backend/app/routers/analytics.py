from collections import Counter
from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import ActivityLog, DailyActivity, Skill, User, utcnow

router = APIRouter(prefix="/analytics", tags=["analytics"])
RISKS = ["Consistent", "Improving", "At Risk", "Decaying", "Inactive"]


def streaks(days: set[date], today: date) -> tuple[int, int]:
    """(current, longest). Today without activity doesn't break a streak that ran through yesterday."""
    day = today if today in days else today - timedelta(days=1)
    current = 0
    while day in days:
        current += 1
        day -= timedelta(days=1)
    longest = run = 0
    prev = None
    for d in sorted(days):
        run = run + 1 if prev and (d - prev).days == 1 else 1
        longest = max(longest, run)
        prev = d
    return current, longest


def _activity_days(db: Session, user_id: int) -> Counter:
    """Activity per day. A source's own calendar wins; sources without one (e.g. after a failed
    calendar fetch) fall back to counting their logs."""
    counts: Counter = Counter()
    with_calendar = set()
    for source, day, n in db.execute(
        select(DailyActivity.source, DailyActivity.day, DailyActivity.count).where(DailyActivity.user_id == user_id)
    ):
        counts[day] += n
        with_calendar.add(source)
    for source, ts in db.execute(select(ActivityLog.source, ActivityLog.timestamp).where(ActivityLog.user_id == user_id)):
        if source not in with_calendar:
            counts[ts.date()] += 1
    return counts


@router.get("/heatmap")
def heatmap(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    since = utcnow().date() - timedelta(days=365)
    counts = _activity_days(db, user.id)
    return [{"date": d.isoformat(), "count": n} for d, n in sorted(counts.items()) if d >= since]


@router.get("/streaks")
def get_streaks(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    current, longest = streaks(set(_activity_days(db, user.id)), utcnow().date())
    return {"current": current, "longest": longest}


@router.get("/summary")
def summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    skills = db.scalars(select(Skill).where(Skill.user_id == user.id)).all()
    current, longest = streaks(set(_activity_days(db, user.id)), utcnow().date())
    breakdown = {r: 0 for r in RISKS}
    for s in skills:
        breakdown[s.risk_category] = breakdown.get(s.risk_category, 0) + 1
    return {
        "total_skills": len(skills),
        "at_risk_count": breakdown["At Risk"] + breakdown["Decaying"] + breakdown["Inactive"],
        "current_streak": current,
        "longest_streak": longest,
        "average_score": round(sum(s.score for s in skills) / len(skills), 4) if skills else 0.0,
        "risk_breakdown": breakdown,
    }
