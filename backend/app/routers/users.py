from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..schemas import UsernameUpdate, UserOut

router = APIRouter(prefix="/users", tags=["users"])


@router.put("/me", response_model=UserOut)
def update_me(body: UsernameUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    taken = db.scalar(select(User.id).where(func.lower(User.username) == body.username.lower(), User.id != user.id))
    if taken:
        raise HTTPException(409, "That username is taken")
    user.username = body.username
    db.commit()
    return UserOut.from_user(user)
