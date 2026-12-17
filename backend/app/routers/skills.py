from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import ActivityLog, Skill, SolvedTopic, User
from ..schemas import SkillDetail, SkillIn, SkillOut
from ..services.scoring import days_until_inactive, forecast, half_life_for, recompute_user

router = APIRouter(prefix="/skills", tags=["skills"])


def skill_out(s: Skill) -> dict:
    return {
        "id": s.id, "skill_name": s.skill_name, "category": s.category, "score": s.score,
        "decay_probability": s.decay_probability, "risk_category": s.risk_category,
        "half_life_days": s.half_life_days, "activity_count": s.activity_count,
        "last_activity_at": s.last_activity_at, "source": s.source,
        "forecast_30": round(forecast(s.score, s.half_life_days, 30), 4),
        "forecast_60": round(forecast(s.score, s.half_life_days, 60), 4),
        "forecast_90": round(forecast(s.score, s.half_life_days, 90), 4),
        "days_until_inactive": days_until_inactive(s.score, s.half_life_days),
    }


def _owned(db: Session, user: User, skill_id: int) -> Skill:
    skill = db.scalar(select(Skill).where(Skill.id == skill_id, Skill.user_id == user.id))
    if not skill:
        raise HTTPException(404, "Skill not found")
    return skill


@router.get("", response_model=list[SkillOut])
def list_skills(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    skills = db.scalars(select(Skill).where(Skill.user_id == user.id).order_by(Skill.skill_name))
    return [skill_out(s) for s in skills]


@router.post("/recompute", response_model=list[SkillOut])
def recompute(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [skill_out(s) for s in recompute_user(db, user.id)]


@router.get("/{skill_id}", response_model=SkillDetail)
def get_skill(skill_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = _owned(db, user, skill_id)
    curve = [{"day": t, "score": round(forecast(s.score, s.half_life_days, t), 4)} for t in range(0, 91)]
    return {**skill_out(s), "curve": curve}


@router.post("", response_model=SkillOut, status_code=201)
def add_skill(body: SkillIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    name = body.skill_name.strip()
    if not name:
        raise HTTPException(422, "Skill name can't be empty")
    exists = db.scalar(select(Skill).where(Skill.user_id == user.id, func.lower(Skill.skill_name) == name.lower()))
    if exists:
        raise HTTPException(409, "You already track a skill with that name")
    skill = Skill(user_id=user.id, skill_name=name, category=body.category,
                  half_life_days=half_life_for(body.category), source="manual")
    db.add(skill)
    db.flush()
    recompute_user(db, user.id)
    return skill_out(skill)


@router.delete("/{skill_id}", status_code=204)
def delete_skill(skill_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = _owned(db, user, skill_id)
    # Activity goes too, otherwise the next recompute would recreate the skill.
    db.execute(delete(ActivityLog).where(ActivityLog.user_id == user.id,
                                         func.lower(ActivityLog.skill_name) == s.skill_name.lower()))
    db.execute(delete(SolvedTopic).where(SolvedTopic.user_id == user.id,
                                         func.lower(SolvedTopic.skill_name) == s.skill_name.lower()))
    db.delete(s)
    db.flush()
    recompute_user(db, user.id)
    return Response(status_code=204)
