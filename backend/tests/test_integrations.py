from urllib.parse import parse_qs, urlparse

from app.crypto import decrypt
from app.database import SessionLocal
from app.models import ActivityLog, User, utcnow
from app.services import github, github_oauth, leetcode


def connect_github(client, monkeypatch, gid="42", login="octo", token="gho_secret"):
    monkeypatch.setattr(github_oauth, "exchange_code", lambda code: token)
    monkeypatch.setattr(github_oauth, "fetch_identity", lambda t: (gid, login))
    url = client.get("/api/integrations/github/authorize").json()["url"]
    state = parse_qs(urlparse(url).query)["state"][0]
    return client.get(f"/api/integrations/github/callback?code=abc&state={state}", follow_redirects=False), url


def test_github_oauth_connects_and_stores_token_encrypted(signup, monkeypatch):
    alice = signup()
    r, url = connect_github(alice, monkeypatch)
    q = parse_qs(urlparse(url).query)
    assert q["client_id"] == ["gh-client"] and q["scope"] == ["read:user"]
    assert q["redirect_uri"] == ["http://localhost:5173/api/integrations/github/callback"]
    assert r.status_code == 303 and r.headers["location"].endswith("/settings?github=connected")

    me = alice.get("/api/auth/me").json()
    assert me["github_connected"] and me["github_username"] == "octo"
    assert "github_token_enc" not in me
    with SessionLocal() as db:
        u = db.get(User, me["id"])
        assert u.github_token_enc != "gho_secret" and decrypt(u.github_token_enc) == "gho_secret"


def test_github_callback_rejects_bad_state_and_duplicate_accounts(signup, client, monkeypatch):
    alice, bob = signup("alice"), signup("bob")
    connect_github(alice, monkeypatch)
    r, _ = connect_github(bob, monkeypatch)  # same GitHub id
    assert "error" in r.headers["location"] and "already" in r.headers["location"]
    assert bob.get("/api/auth/me").json()["github_connected"] is False

    bad = client.get("/api/integrations/github/callback?code=abc&state=forged", follow_redirects=False)
    assert "github=error" in bad.headers["location"]


def test_sync_requires_a_verified_link_and_uses_the_users_token(signup, monkeypatch):
    alice = signup()
    assert alice.post("/api/sync/github").status_code == 400
    assert alice.post("/api/sync/leetcode").status_code == 400
    assert alice.post("/api/sync/all").status_code == 400

    connect_github(alice, monkeypatch)
    seen = {}

    def fake_fetch(username, token=None):
        seen.update(username=username, token=token)
        return [{"skill_name": "Python", "activity_type": "commit", "timestamp": utcnow(), "difficulty": None}], [], None
    monkeypatch.setattr(github, "fetch_activity", fake_fetch)
    assert alice.post("/api/sync/github").status_code == 200
    assert seen == {"username": "octo", "token": "gho_secret"}
    assert [s["skill_name"] for s in alice.get("/api/skills").json()] == ["Python"]
    assert alice.get("/api/sync/status").json()["status"] == "idle"


def test_github_disconnect_removes_its_data(signup, monkeypatch):
    alice = signup()
    connect_github(alice, monkeypatch)
    monkeypatch.setattr(github, "fetch_activity", lambda u, t=None: (
        [{"skill_name": "Go", "activity_type": "commit", "timestamp": utcnow(), "difficulty": None}], [], None))
    alice.post("/api/sync/github")
    alice.post("/api/skills", json={"skill_name": "Manual skill"})
    me = alice.delete("/api/integrations/github").json()
    assert not me["github_connected"] and me["github_username"] is None
    assert [s["skill_name"] for s in alice.get("/api/skills").json()] == ["Manual skill"]
    with SessionLocal() as db:
        assert db.query(ActivityLog).count() == 0


def test_leetcode_code_verification(signup, monkeypatch):
    alice, bob = signup("alice"), signup("bob")
    me = alice.post("/api/integrations/leetcode/start", json={"username": "lc_alice"}).json()
    code = me["leetcode_pending"]["code"]
    assert code.startswith("sentinel-") and not me["leetcode_verified"] and me["leetcode_username"] is None
    assert alice.post("/api/sync/leetcode").status_code == 400  # unverified usernames can't sync

    monkeypatch.setattr(leetcode, "fetch_about_me", lambda u: "I like graphs")
    r = alice.post("/api/integrations/leetcode/verify")
    assert r.status_code == 400 and "couldn't find the code" in r.json()["detail"]

    monkeypatch.setattr(leetcode, "fetch_about_me", lambda u: f"hi! {code.upper()} thanks")
    me = alice.post("/api/integrations/leetcode/verify").json()
    assert me["leetcode_verified"] and me["leetcode_username"] == "lc_alice" and me["leetcode_pending"] is None

    # nobody else can claim an account that's already verified
    assert bob.post("/api/integrations/leetcode/start", json={"username": "LC_ALICE"}).status_code == 409

    monkeypatch.setattr(leetcode, "fetch_activity", lambda u: {
        "activities": [{"skill_name": "Array", "activity_type": "solve", "timestamp": utcnow(), "difficulty": "Easy"}],
        "stats": {"all": 1, "easy": 1, "medium": 0, "hard": 0}, "calendar": [], "topics": {"Array": 1}, "note": None})
    assert alice.post("/api/sync/leetcode").status_code == 200
    assert alice.get("/api/auth/me").json()["leetcode_stats"]["all"] == 1

    me = alice.delete("/api/integrations/leetcode").json()
    assert not me["leetcode_verified"] and me["leetcode_stats"] is None
    assert alice.get("/api/skills").json() == []


def test_leetcode_verify_needs_a_fresh_code(signup):
    alice = signup()
    assert alice.post("/api/integrations/leetcode/verify").status_code == 400
    assert alice.post("/api/integrations/leetcode/start", json={"username": "bad name!"}).status_code == 422
