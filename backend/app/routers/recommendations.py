from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import case, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Recommendation, User
from ..schemas import FeedbackIn, RecoOut

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("", response_model=list[RecoOut])
def list_recos(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pending_first = case((Recommendation.status == "pending", 0), else_=1)
    return db.scalars(
        select(Recommendation)
        .where(Recommendation.user_id == user.id, Recommendation.status != "dismissed")
        .order_by(pending_first, Recommendation.priority.desc())
    ).all()


@router.post("/{reco_id}/feedback", response_model=RecoOut)
def feedback(reco_id: int, body: FeedbackIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reco = db.scalar(select(Recommendation).where(Recommendation.id == reco_id, Recommendation.user_id == user.id))
    if not reco:
        raise HTTPException(404, "Recommendation not found")
    reco.status = "accepted" if body.accepted else "dismissed"
    db.commit()
    return reco
