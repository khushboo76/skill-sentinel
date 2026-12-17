import json
from datetime import datetime
from typing import Literal, Optional

from .models import utcnow
from .security import validate_password

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class SignupIn(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")
    email: EmailStr
    password: str

    @model_validator(mode="after")
    def _check_password(self):
        validate_password(self.password, (self.username, str(self.email)))
        return self


class LoginIn(BaseModel):
    username: str = Field(max_length=255)  # username or email
    password: str = Field(max_length=128)


class EmailIn(BaseModel):
    email: EmailStr


class TokenIn(BaseModel):
    token: str = Field(min_length=10, max_length=200)


class ResetIn(TokenIn):
    password: str


class ChangePasswordIn(BaseModel):
    current_password: Optional[str] = Field(default=None, max_length=128)
    new_password: str


class GoogleIn(BaseModel):
    credential: str = Field(min_length=20, max_length=4096)


class LeetcodeStartIn(BaseModel):
    username: str = Field(min_length=1, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")


class UsernameUpdate(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[A-Za-z0-9_.-]+$")


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    email_verified: bool
    has_password: bool
    google_linked: bool
    github_connected: bool
    github_username: Optional[str]
    leetcode_verified: bool
    leetcode_username: Optional[str]
    leetcode_pending: Optional[dict]  # {username, code, expires_at} while a verification is open
    last_sync_at: Optional[datetime]
    sync_status: str
    sync_error: Optional[str]
    leetcode_stats: Optional[dict]
    created_at: datetime

    @classmethod
    def from_user(cls, u) -> "UserOut":
        pending = None
        if u.leetcode_pending_username and u.leetcode_verify_code and u.leetcode_verify_expires and u.leetcode_verify_expires > utcnow():
            pending = {"username": u.leetcode_pending_username, "code": u.leetcode_verify_code,
                       "expires_at": u.leetcode_verify_expires.isoformat()}
        return cls(
            id=u.id, username=u.username, email=u.email, email_verified=u.email_verified, has_password=u.has_password,
            google_linked=bool(u.google_sub), github_connected=bool(u.github_id),
            github_username=u.github_username if u.github_id else None,
            leetcode_verified=u.leetcode_verified, leetcode_username=u.leetcode_username if u.leetcode_verified else None,
            leetcode_pending=pending, last_sync_at=u.last_sync_at, sync_status=u.sync_status, sync_error=u.sync_error,
            leetcode_stats=json.loads(u.leetcode_stats) if u.leetcode_stats else None, created_at=u.created_at,
        )


class AuthOut(BaseModel):
    user: Optional[UserOut] = None
    verification_required: bool = False


class MessageOut(BaseModel):
    message: str


class SkillIn(BaseModel):
    skill_name: str = Field(min_length=1, max_length=100)
    category: Literal["language", "dsa", "other"] = "other"


class SkillOut(BaseModel):
    id: int
    skill_name: str
    category: str
    score: float
    decay_probability: float
    risk_category: str
    half_life_days: int
    activity_count: int
    last_activity_at: Optional[datetime]
    source: str
    forecast_30: float
    forecast_60: float
    forecast_90: float
    days_until_inactive: int


class ForecastPoint(BaseModel):
    day: int
    score: float


class SkillDetail(SkillOut):
    curve: list[ForecastPoint]


class RecoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type: str
    title: str
    content: str
    skill_target: str
    priority: float
    status: str
    created_at: datetime


class FeedbackIn(BaseModel):
    accepted: bool


class SyncStatusOut(BaseModel):
    status: str
    last_sync_at: Optional[datetime]
    error: Optional[str]
