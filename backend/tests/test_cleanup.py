import httpx
from sqlalchemy import func, select

from app.config import settings
from app.crypto import encrypt
from app.database import SessionLocal
from app.models import (ActivityLog, AuthToken, DailyActivity, Recommendation, Skill, SolvedTopic, User, utcnow)
from scripts import cleanup

from test_app import seed


def _count(db, model, **where):
    return db.scalar(select(func.count()).select_from(model).filter_by(**where))


def _rich_account(client, db, github_token=None):
    """Signed-in user with activity, calendars, topic totals and links, as a real user would have."""
    seed(client)
    me = client.get("/api/auth/me").json()
    u = db.get(User, me["id"])
    u.google_sub, u.github_id, u.github_username = f"g-{u.id}", f"gh-{u.id}", f"gh{u.id}"
    u.github_token_enc = encrypt(github_token) if github_token else None
    u.leetcode_username, u.leetcode_verified, u.leetcode_verify_code = f"lc{u.id}", True, "sentinel-abc"
    db.add_all([DailyActivity(user_id=u.id, source="github", day=utcnow().date(), count=3),
                SolvedTopic(user_id=u.id, skill_name="Array", solved=4)])
    db.commit()
    return u.id


def test_cleanup_removes_named_accounts_and_demo_and_nothing_else(signup, monkeypatch):
    t1, t2, keeper = signup("target1"), signup("target2"), signup("keeper")
    with SessionLocal() as db:
        ids = {n: _rich_account(c, db, "gho_tok") for n, c in (("t1", t1), ("t2", t2), ("keeper", keeper))}
        # an old demo user, and demo rows inside a real account (from the removed "Load demo data" button)
        demo = User(username="demo", email="demo@example.com", hashed_password="x", email_verified=True)
        db.add(demo)
        db.flush()
        for name in ("Python", "Rust"):
            db.add(ActivityLog(user_id=demo.id, source="demo", activity_type="commit", skill_name=name, timestamp=utcnow()))
        db.add(ActivityLog(user_id=ids["keeper"], source="demo", activity_type="commit", skill_name="Cobol", timestamp=utcnow()))
        db.add(Skill(user_id=ids["keeper"], skill_name="Cobol", category="language", source="demo"))
        db.add(AuthToken(user_id=ids["t1"], kind="reset", token_hash="h" * 64, expires_at=utcnow()))
        db.commit()
        keeper_logs = _count(db, ActivityLog, user_id=ids["keeper"], source="github") + _count(db, ActivityLog, user_id=ids["keeper"], source="leetcode")

        calls = []
        monkeypatch.setattr(httpx, "request", lambda method, url, **kw: calls.append((method, url, kw["json"])) or httpx.Response(204))

        # dry run changes nothing
        assert cleanup.run(db, ["TARGET1@example.com", "target2@example.com"], apply=False, out=lambda *_: None)
        assert _count(db, User) == 4

        lines = []
        assert cleanup.run(db, ["TARGET1@example.com", "target2@example.com"], apply=True, revoke_github=True, out=lines.append)
        assert any("VERIFIED" in l for l in lines)

        left = {u.username for u in db.scalars(select(User))}
        assert left == {"keeper"}
        for model in (AuthToken, ActivityLog, DailyActivity, SolvedTopic, Skill, Recommendation):
            assert _count(db, model, user_id=ids["t1"]) == 0 and _count(db, model, user_id=ids["t2"]) == 0
        assert _count(db, ActivityLog, source="demo") == 0 and _count(db, Skill, source="demo") == 0
        # the keeper's own data is intact; only the demo rows inside it are gone
        assert _count(db, ActivityLog, user_id=ids["keeper"], source="github") + _count(db, ActivityLog, user_id=ids["keeper"], source="leetcode") == keeper_logs
        assert _count(db, DailyActivity, user_id=ids["keeper"]) == 1 and _count(db, SolvedTopic, user_id=ids["keeper"]) == 1
        assert "Cobol" not in {s.skill_name for s in db.scalars(select(Skill).where(Skill.user_id == ids["keeper"]))}
        assert db.get(User, ids["keeper"]).github_token_enc is not None
        # GitHub grants were revoked with the user's real token
        assert [c[2] for c in calls] == [{"access_token": "gho_tok"}, {"access_token": "gho_tok"}]
        assert all(c[0] == "DELETE" and f"/applications/{settings.github_client_id}/grant" in c[1] for c in calls)

    # the deleted people's sessions no longer work, the keeper's still does
    assert t1.get("/api/auth/me").status_code == 401 and t2.get("/api/skills").status_code == 401
    assert keeper.get("/api/auth/me").status_code == 200
    # and their github / leetcode accounts are free to be linked again by someone else
    with SessionLocal() as db:
        assert _count(db, User, github_id=f"gh-{ids['t1']}") == 0
