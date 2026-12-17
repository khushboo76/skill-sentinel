from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text, false, true
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


def utcnow() -> datetime:
    """Naive UTC now. Every timestamp in the database is naive UTC."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (Index("ux_users_google_sub", "google_sub", unique=True),
                      Index("ux_users_github_id", "github_id", unique=True))

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    github_username: Mapped[Optional[str]] = mapped_column(String(100))
    leetcode_username: Mapped[Optional[str]] = mapped_column(String(100))
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    sync_status: Mapped[str] = mapped_column(String(20), default="idle")
    # Small additions to the PRD model: last sync error text and LeetCode solved counts (JSON).
    sync_error: Mapped[Optional[str]] = mapped_column(Text)
    leetcode_stats: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    # Auth. Google-only accounts get a random unusable hash and has_password = False.
    email_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    has_password: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())
    token_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    google_sub: Mapped[Optional[str]] = mapped_column(String(64))
    # github_username / leetcode_username only count as the user's own once verified:
    # GitHub through OAuth (github_id set), LeetCode through a code in the profile (leetcode_verified).
    github_id: Mapped[Optional[str]] = mapped_column(String(32))
    github_token_enc: Mapped[Optional[str]] = mapped_column(Text)
    leetcode_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    leetcode_pending_username: Mapped[Optional[str]] = mapped_column(String(100))
    leetcode_verify_code: Mapped[Optional[str]] = mapped_column(String(40))
    leetcode_verify_expires: Mapped[Optional[datetime]] = mapped_column(DateTime)


class AuthToken(Base):
    """Single-use links sent by email (verify, reset). Only a hash is stored."""
    __tablename__ = "auth_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20))  # verify | reset
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class ActivityLog(Base):
    __tablename__ = "activity_logs"
    __table_args__ = (Index("ix_activity_user_ts", "user_id", "timestamp"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    source: Mapped[str] = mapped_column(String(20))  # github | leetcode
    activity_type: Mapped[str] = mapped_column(String(20))  # commit | repo_push | solve
    skill_name: Mapped[str] = mapped_column(String(100))
    difficulty: Mapped[Optional[str]] = mapped_column(String(10))
    timestamp: Mapped[datetime] = mapped_column(DateTime)


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    skill_name: Mapped[str] = mapped_column(String(100))
    category: Mapped[str] = mapped_column(String(20), default="other")  # language | dsa | other
    score: Mapped[float] = mapped_column(Float, default=0.0)
    decay_probability: Mapped[float] = mapped_column(Float, default=1.0)
    risk_category: Mapped[str] = mapped_column(String(20), default="Inactive")
    half_life_days: Mapped[int] = mapped_column(Integer, default=30)
    activity_count: Mapped[int] = mapped_column(Integer, default=0)
    last_activity_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    source: Mapped[str] = mapped_column(String(20), default="manual")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    type: Mapped[str] = mapped_column(String(20))  # DSA | Project | Learning
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)
    skill_target: Mapped[str] = mapped_column(String(100))
    priority: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | accepted | dismissed
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class DailyActivity(Base):
    """Per-day totals from a source's own calendar (GitHub contribution graph, LeetCode submissions).
    The heatmap and streaks use these when present, since logs are split per skill."""
    __tablename__ = "daily_activity"
    __table_args__ = (Index("ix_daily_user_source", "user_id", "source"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    source: Mapped[str] = mapped_column(String(20))
    day: Mapped[date] = mapped_column(Date)
    count: Mapped[int] = mapped_column(Integer)


class SolvedTopic(Base):
    """All-time solved count per topic from LeetCode. Undated, so it creates the skill and its
    activity count but cannot move its score; only dated submissions do that."""
    __tablename__ = "solved_topics"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    skill_name: Mapped[str] = mapped_column(String(100))
    solved: Mapped[int] = mapped_column(Integer)
