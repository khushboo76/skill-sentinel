"""Permanently delete accounts by email, plus any leftover demo data. Dry run unless --apply.

    python -m scripts.cleanup --email someone@example.com --email other@example.com            # shows what would go
    python -m scripts.cleanup --email someone@example.com --email other@example.com --apply --revoke-github

Run it from the backend folder; it uses the DATABASE_URL in backend/.env. It deletes only the named
accounts, rows tagged as demo data, and what was derived from the demo rows. Everyone else's own
data is left alone, which the final verification step checks.

Sessions are stateless cookies, so deleting the user row is what ends them: the next request from
those browsers is rejected as signed out.
"""
import argparse
import sys

import httpx
from sqlalchemy import and_, delete, func, or_, select
from sqlalchemy.orm import Session

from app.config import settings
from app.crypto import decrypt
from app.database import SessionLocal, engine
from app.models import ActivityLog, AuthToken, DailyActivity, Recommendation, Skill, SolvedTopic, User
from app.services.scoring import recompute_user

# Everything that hangs off a user. The users row itself holds the Google link, GitHub link and token,
# LeetCode link and verification code, and sync status, so deleting it removes those too.
PER_USER = (AuthToken, ActivityLog, DailyActivity, SolvedTopic, Skill, Recommendation)
LEGACY_DEMO_EMAIL = "demo@example.com"
LEGACY_DEMO_USERNAME = "demo"


def _ids(db: Session, emails: list[str]) -> tuple[list[int], list[int]]:
    wanted = [e.strip().lower() for e in emails if e.strip()]
    targets = db.scalars(select(User.id).where(func.lower(User.email).in_(wanted))).all() if wanted else []
    demo = db.scalars(select(User.id).where(and_(func.lower(User.email) == LEGACY_DEMO_EMAIL,
                                                 User.username == LEGACY_DEMO_USERNAME))).all()
    return list(targets), [d for d in demo if d not in targets]


def _counts(db: Session, user_ids: list[int]) -> dict:
    out = {"users": db.scalar(select(func.count()).select_from(User).where(User.id.in_(user_ids))) if user_ids else 0}
    for model in PER_USER:
        out[model.__tablename__] = db.scalar(select(func.count()).select_from(model).where(model.user_id.in_(user_ids))) if user_ids else 0
    return out


def _demo_rows(db: Session) -> dict:
    return {"activity_logs": db.scalar(select(func.count()).select_from(ActivityLog).where(ActivityLog.source == "demo")),
            "skills": db.scalar(select(func.count()).select_from(Skill).where(Skill.source == "demo"))}


def _bystanders(db: Session, exclude: list[int]) -> dict:
    """Counts of other people's own (non-demo) rows, compared before and after to prove nothing else moved."""
    keep = User.id.notin_(exclude) if exclude else True
    snap = {"users": db.scalar(select(func.count()).select_from(User).where(keep))}
    for model in (DailyActivity, SolvedTopic):
        snap[model.__tablename__] = db.scalar(select(func.count()).select_from(model).where(model.user_id.notin_(exclude) if exclude else True))
    snap["activity_logs"] = db.scalar(select(func.count()).select_from(ActivityLog).where(
        ActivityLog.source != "demo", ActivityLog.user_id.notin_(exclude) if exclude else True))
    return snap


def _revoke_github(db: Session, user_ids: list[int]) -> list[str]:
    """Ask GitHub to drop the OAuth grant, so the connection disappears on GitHub's side as well."""
    notes = []
    if not settings.github_enabled:
        return ["GitHub OAuth keys aren't set in this environment, so grants were not revoked on GitHub."]
    for user in db.scalars(select(User).where(User.id.in_(user_ids), User.github_token_enc.is_not(None))):
        token = decrypt(user.github_token_enc)
        if not token:
            notes.append(f"user {user.id}: stored GitHub token could not be decrypted (SECRET_KEY changed?), revoke it at github.com/settings/applications")
            continue
        try:
            r = httpx.request("DELETE", f"https://api.github.com/applications/{settings.github_client_id}/grant", timeout=15,
                              auth=(settings.github_client_id, settings.github_client_secret),
                              headers={"Accept": "application/vnd.github+json", "User-Agent": "skill-sentinel"},
                              json={"access_token": token})
            ok = r.status_code in (204, 404)  # 404: already revoked
            notes.append(f"user {user.id}: GitHub grant {'revoked' if ok else f'NOT revoked (HTTP {r.status_code})'}")
        except httpx.HTTPError as e:
            notes.append(f"user {user.id}: GitHub grant NOT revoked ({e.__class__.__name__})")
    return notes


def run(db: Session, emails: list[str], apply: bool, revoke_github: bool = False, out=print) -> bool:
    targets, demo_users = _ids(db, emails)
    doomed = targets + demo_users
    found = {e.strip().lower() for e in emails}
    present = {e.lower() for e in db.scalars(select(User.email).where(User.id.in_(targets)))} if targets else set()
    for missing in sorted(found - present):
        out(f"  no account with email {missing}")

    out(f"Accounts to delete: {len(targets)} named + {len(demo_users)} demo user")
    out(f"  rows owned by them: {_counts(db, doomed)}")
    out(f"  demo-tagged rows anywhere: {_demo_rows(db)}")
    if not apply:
        out("Dry run only. Re-run with --apply to delete.")
        return True

    before = _bystanders(db, doomed)
    if revoke_github:
        for line in _revoke_github(db, doomed):
            out("  " + line)

    # 1. the accounts and everything they own
    if doomed:
        for model in PER_USER:
            db.execute(delete(model).where(model.user_id.in_(doomed)))
        db.execute(delete(User).where(User.id.in_(doomed)))

    # 2. demo rows that ended up in other people's accounts (from the old "Load demo data" button)
    affected = set(db.scalars(select(ActivityLog.user_id).where(ActivityLog.source == "demo")).all())
    affected |= set(db.scalars(select(Skill.user_id).where(Skill.source == "demo")).all())
    db.execute(delete(ActivityLog).where(ActivityLog.source == "demo"))
    db.execute(delete(Skill).where(Skill.source == "demo"))
    db.flush()
    for uid in affected:
        recompute_user(db, uid)  # rescore from what remains and rebuild pending recommendations
        names = {n.lower() for n in db.scalars(select(Skill.skill_name).where(Skill.user_id == uid))}
        for rec in db.scalars(select(Recommendation).where(Recommendation.user_id == uid, Recommendation.status != "pending")):
            if rec.skill_target.lower() not in names:  # accepted/dismissed items that only existed for demo skills
                db.delete(rec)
    db.commit()

    # 3. verify
    problems = []
    if targets and db.scalar(select(func.count()).select_from(User).where(func.lower(User.email).in_([e.strip().lower() for e in emails]))):
        problems.append("a named account still exists")
    left = _counts(db, doomed)
    problems += [f"{t} still has {n} rows for deleted users" for t, n in left.items() if n]
    for k, v in _demo_rows(db).items():
        if v:
            problems.append(f"{v} demo rows remain in {k}")
    if db.scalar(select(func.count()).select_from(User).where(and_(func.lower(User.email) == LEGACY_DEMO_EMAIL, User.username == LEGACY_DEMO_USERNAME))):
        problems.append("demo user still exists")
    after = _bystanders(db, doomed)
    if after != before:
        problems.append(f"other users' data changed: before {before}, after {after}")
    out("VERIFIED: nothing left for the deleted accounts, no demo data remains, other users untouched." if not problems
        else "VERIFICATION FAILED:\n  " + "\n  ".join(problems))
    return not problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--email", action="append", default=[], help="account to delete (repeatable)")
    ap.add_argument("--apply", action="store_true", help="actually delete (default is a dry run)")
    ap.add_argument("--revoke-github", action="store_true", help="also revoke their GitHub OAuth grants (needs network and GITHUB_CLIENT_* set)")
    args = ap.parse_args()
    print(f"Database: {engine.url.render_as_string(hide_password=True)}")
    with SessionLocal() as db:
        return 0 if run(db, args.email, args.apply, args.revoke_github) else 1


if __name__ == "__main__":
    sys.exit(main())
