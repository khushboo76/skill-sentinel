from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .config import settings
from .database import get_db
from .models import User
from .security import decode_session_token


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get(settings.session_cookie_name)
    ident = decode_session_token(token) if token else None
    user = db.get(User, ident[0]) if ident else None
    if not user or user.token_version != ident[1]:
        raise HTTPException(401, "Not authenticated")
    return user
