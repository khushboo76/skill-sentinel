"""Deterministic skill scoring (PRD section 6). Pure functions first, DB glue at the bottom."""
import math
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import ActivityLog, Skill, SolvedTopic, utcnow
from . import recommender

HALF_LIFE = {"dsa": 60, "language": 45, "other": 30}
INACTIVE_BELOW = 0.15
NO_ACTIVITY_DAYS = 999.0


def half_life_for(category: str) -> int:
    return HALF_LIFE.get(category, 30)


def forecast(score: float, half_life: float, days_ahead: float) -> float:
    return score * 0.5 ** (days_ahead / half_life)


def days_until_inactive(score: float, half_life: float) -> int:
    """First whole day on which the no-activity forecast is below 0.15."""
    if score < INACTIVE_BELOW:
        return 0
    return math.floor(half_life * math.log2(score / INACTIVE_BELOW)) + 1


def risk_category(d: float, decay: float, n30: int, prev30: int, score: float) -> str:
    if d > 60:
        return "Inactive"
    if decay >= 0.6:
        return "Decaying"
    if decay >= 0.35:
        return "At Risk"
    if n30 > 0 and n30 >= 1.3 * prev30 and score >= 0.4:
        return "Improving"
    return "Consistent"


def compute_skill(timestamps: list[datetime], category: str, now: datetime) -> dict:
    ts = [t for t in timestamps if t <= now]
    half_life = half_life_for(category)
    last = max(ts) if ts else None
    d = max(0.0, (now - last).total_seconds() / 86400) if last else NO_ACTIVITY_DAYS

    recency = 0.5 ** (d / half_life)
    n30 = sum(1 for t in ts if now - timedelta(days=30) < t)
    prev30 = sum(1 for t in ts if now - timedelta(days=60) < t <= now - timedelta(days=30))
    frequency = min(1.0, n30 / 10)

    active_weeks = 0
    for i in range(8):
        end = now - timedelta(days=7 * i)
        if any(end - timedelta(days=7) < t <= end for t in ts):
            active_weeks += 1
    consistency = active_weeks / 8

    score = 0.5 * recency + 0.3 * frequency + 0.2 * consistency
    decay = 1 - recency
    if n30 < prev30:
        decay = min(1.0, decay + 0.15)

    return {
        "score": round(score, 4),
        "decay_probability": round(decay, 4),
        "risk_category": risk_category(d, decay, n30, prev30, score),
        "half_life_days": half_life,
        "activity_count": len(ts),
        "last_activity_at": last,
    }


def recompute_user(db: Session, user_id: int, now: Optional[datetime] = None) -> list[Skill]:
    """Create skills from activity, rescore every skill, rebuild pending recommendations."""
    now = now or utcnow()
    rows = db.execute(
        select(ActivityLog.skill_name, ActivityLog.timestamp, ActivityLog.source, ActivityLog.activity_type)
        .where(ActivityLog.user_id == user_id)
    ).all()

    times: dict[str, list[datetime]] = defaultdict(list)
    meta: dict[str, tuple] = {}
    for name, ts, source, kind in rows:
        key = name.lower()
        times[key].append(ts)
        meta.setdefault(key, (name, source, kind))

    skills = {s.skill_name.lower(): s for s in db.scalars(select(Skill).where(Skill.user_id == user_id))}
    for key, (name, source, kind) in meta.items():
        if key not in skills:
            skill = Skill(user_id=user_id, skill_name=name, source=source,
                          category="dsa" if kind == "solve" else "language")
            db.add(skill)
            skills[key] = skill

    solved = {n.lower(): (n, c) for n, c in db.execute(
        select(SolvedTopic.skill_name, SolvedTopic.solved).where(SolvedTopic.user_id == user_id))}
    for key, (name, _) in solved.items():
        if key not in skills:
            skill = Skill(user_id=user_id, skill_name=name, source="leetcode", category="dsa")
            db.add(skill)
            skills[key] = skill

    for key, skill in skills.items():
        for field, value in compute_skill(times.get(key, []), skill.category, now).items():
            setattr(skill, field, value)
        if key in solved:  # the all-time total is a better activity count than the few dated submissions
            skill.activity_count = max(skill.activity_count, solved[key][1])

    db.flush()
    recommender.generate(db, user_id, list(skills.values()))
    db.commit()
    return sorted(skills.values(), key=lambda s: s.skill_name.lower())
