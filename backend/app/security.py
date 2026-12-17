import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from .config import settings

_pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
ALGORITHM = "HS256"


def _b(password: str) -> bytes:
    return password.encode("utf-8")[:72]  # bcrypt only reads 72 bytes; validate_password rejects longer ones


def hash_password(password: str) -> str:
    return _pwd.hash(_b(password))


def verify_password(password: str, hashed: str) -> bool:
    return _pwd.verify(_b(password), hashed)


# Compared against when the account doesn't exist, so login takes the same time either way.
DUMMY_HASH = hash_password("not-a-real-password-1")


def validate_password(password: str, identifiers: tuple = ()) -> None:
    """Raises ValueError with a message meant for the user."""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters")
    if len(password.encode("utf-8")) > 72:
        raise ValueError("Password must be at most 72 bytes")
    if not (re.search(r"[A-Za-z]", password) and re.search(r"\d", password)):
        raise ValueError("Password must contain at least one letter and one number")
    if any(i and password.lower() == i.lower() for i in identifiers):
        raise ValueError("Password can't be the same as your username or email")


def _exp(**delta) -> datetime:
    return datetime.now(timezone.utc) + timedelta(**delta)


def create_session_token(user_id: int, version: int) -> str:
    # "v" lets a password change or reset end every existing session.
    return jwt.encode({"sub": str(user_id), "v": version, "exp": _exp(days=settings.session_days)},
                      settings.secret_key, algorithm=ALGORITHM)


def decode_session_token(token: str) -> Optional[tuple[int, int]]:
    try:
        p = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
        if p.get("purpose"):
            return None
        return int(p["sub"]), int(p.get("v", 0))
    except (JWTError, KeyError, ValueError):
        return None


def create_state(user_id: int, purpose: str, minutes: int = 10) -> str:
    """Signed, short-lived value for OAuth redirects; ties the callback back to the user who started it."""
    return jwt.encode({"sub": str(user_id), "purpose": purpose, "exp": _exp(minutes=minutes)},
                      settings.secret_key, algorithm=ALGORITHM)


def read_state(state: str, purpose: str) -> Optional[int]:
    try:
        p = jwt.decode(state, settings.secret_key, algorithms=[ALGORITHM])
        return int(p["sub"]) if p.get("purpose") == purpose else None
    except (JWTError, KeyError, ValueError):
        return None


def new_secret_token() -> str:
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
