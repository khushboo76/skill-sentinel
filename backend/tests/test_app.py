from datetime import timedelta

from app.database import SessionLocal
from app.models import ActivityLog, utcnow


def seed(client):
    """Give a signed-in user some dated activity, then score it."""
    uid = client.get("/api/auth/me").json()["id"]
    now = utcnow()
    plan = [("Python", "commit", "github", 0, 40), ("Java", "commit", "github", 80, 100),
            ("Array", "solve", "leetcode", 3, 30), ("Graph", "solve", "leetcode", 35, 70)]
    with SessionLocal() as db:
        for name, kind, source, newest, oldest in plan:
            for ago in range(newest, oldest, 3):
                db.add(ActivityLog(user_id=uid, source=source, activity_type=kind, skill_name=name,
                                   timestamp=now - timedelta(days=ago)))
        db.commit()
    assert client.post("/api/skills/recompute").status_code == 200


def test_scoring_analytics_and_isolation(signup):
    alice, bob = signup("alice"), signup("bob")
    assert alice.get("/api/skills").json() == []
    seed(alice)

    skills = {s["skill_name"]: s for s in alice.get("/api/skills").json()}
    assert set(skills) == {"Python", "Java", "Array", "Graph"}
    assert skills["Java"]["risk_category"] == "Inactive" and skills["Graph"]["risk_category"] == "At Risk"
    assert skills["Array"]["category"] == "dsa" and skills["Python"]["category"] == "language"
    assert alice.get("/api/recommendations").json()
    summary = alice.get("/api/analytics/summary").json()
    assert summary["total_skills"] == 4 and summary["at_risk_count"] == 2
    assert alice.get("/api/analytics/heatmap").json()
    sid = skills["Python"]["id"]
    assert len(alice.get(f"/api/skills/{sid}").json()["curve"]) == 91

    assert bob.get("/api/skills").json() == []
    assert bob.get(f"/api/skills/{sid}").status_code == 404
    assert bob.delete(f"/api/skills/{sid}").status_code == 404


def test_skills_crud_and_feedback(signup):
    h = signup()
    r = h.post("/api/skills", json={"skill_name": "Rust", "category": "language"})
    assert r.status_code == 201 and r.json()["risk_category"] == "Inactive"
    assert h.post("/api/skills", json={"skill_name": "rust"}).status_code == 409

    recos = h.get("/api/recommendations").json()
    assert recos and recos[0]["skill_target"] == "Rust"
    h.post(f"/api/recommendations/{recos[0]['id']}/feedback", json={"accepted": False})
    h.post("/api/skills/recompute")
    assert recos[0]["title"] not in [x["title"] for x in h.get("/api/recommendations").json()]

    assert h.delete(f"/api/skills/{r.json()['id']}").status_code == 204
    assert h.get("/api/skills").json() == []


def test_change_username(signup):
    a, b = signup("alice"), signup("bob")
    assert a.put("/api/users/me", json={"username": "bob"}).status_code == 409
    assert a.put("/api/users/me", json={"username": "alice2"}).json()["username"] == "alice2"
