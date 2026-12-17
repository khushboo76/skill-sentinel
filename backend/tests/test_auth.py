import time
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from jose import jwk, jwt

from app.config import settings
from app.database import SessionLocal
from app.main import app
from app.models import AuthToken, User, utcnow
from app.services import google

from conftest import PASSWORD, token_from


def body(name="alice", password=PASSWORD):
    return {"username": name, "email": f"{name}@example.com", "password": password}


def test_signup_login_logout_cookie_session(client, outbox):
    r = client.post("/api/auth/signup", json=body())
    assert r.status_code == 201 and r.json()["user"]["username"] == "alice"
    assert "set-cookie" in r.headers and "HttpOnly" in r.headers["set-cookie"] and "SameSite=lax" in r.headers["set-cookie"]
    assert client.get("/api/auth/me").json()["email"] == "alice@example.com"

    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401

    for ident in ("alice", "ALICE@example.com"):
        assert client.post("/api/auth/login", json={"username": ident, "password": PASSWORD}).status_code == 200
    assert client.get("/api/auth/me").status_code == 200


@pytest.mark.parametrize("pw", ["short1", "allletters", "12345678", "alice-alice"[:0] + "a" * 73 + "1"])
def test_weak_passwords_rejected(client, pw):
    assert client.post("/api/auth/signup", json=body(password=pw)).status_code == 422


def test_duplicate_and_bad_credentials(client, signup):
    signup("alice")
    assert client.post("/api/auth/signup", json=body("ALICE")).status_code == 409
    bad = client.post("/api/auth/login", json={"username": "alice", "password": "wrong-pass-1"})
    assert bad.status_code == 401 and bad.json()["detail"] == "Incorrect username or password"
    nobody = client.post("/api/auth/login", json={"username": "nobody", "password": "wrong-pass-1"})
    assert nobody.json() == bad.json()


def test_routes_are_protected(client):
    for path in ("/api/auth/me", "/api/skills", "/api/recommendations", "/api/analytics/summary"):
        assert client.get(path).status_code == 401
    client.cookies.set(settings.session_cookie_name, "garbage")
    assert client.get("/api/skills").status_code == 401


def test_login_is_rate_limited(client, signup):
    signup("alice")
    codes = [client.post("/api/auth/login", json={"username": "alice", "password": "wrong-pass-1"}).status_code for _ in range(10)]
    assert codes[:8] == [401] * 8 and codes[8] == 429
    # even the right password is refused while locked out
    assert client.post("/api/auth/login", json={"username": "alice", "password": PASSWORD}).status_code == 429


def test_cross_site_writes_are_blocked(client, signup):
    alice = signup()
    r = alice.post("/api/skills", json={"skill_name": "Rust"}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    ok = alice.post("/api/skills", json={"skill_name": "Rust"}, headers={"Origin": "http://localhost:5173"})
    assert ok.status_code == 201


# ---- email verification ----

def test_email_verification_flow(client, outbox):
    client.post("/api/auth/signup", json=body())
    assert outbox[-1][0] == "alice@example.com" and "Verify" in outbox[-1][1]
    token = token_from(outbox)
    assert client.get("/api/auth/me").json()["email_verified"] is False

    assert client.post("/api/auth/verify-email", json={"token": token}).status_code == 200
    assert client.get("/api/auth/me").json()["email_verified"] is True
    assert client.post("/api/auth/verify-email", json={"token": token}).status_code == 400  # single use


def test_login_blocked_until_verified_when_required(client, outbox, monkeypatch):
    monkeypatch.setattr(settings, "require_email_verification", True)
    r = client.post("/api/auth/signup", json=body())
    assert r.json() == {"user": None, "verification_required": True}
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json={"username": "alice", "password": PASSWORD}).status_code == 403

    client.post("/api/auth/verify-email", json={"token": token_from(outbox)})
    assert client.post("/api/auth/login", json={"username": "alice", "password": PASSWORD}).status_code == 200


def test_resend_verification(client, outbox):
    client.post("/api/auth/signup", json=body())
    before = len(outbox)
    assert client.post("/api/auth/resend-verification", json={"email": "alice@example.com"}).status_code == 202
    assert len(outbox) == before + 1
    assert client.post("/api/auth/resend-verification", json={"email": "ghost@example.com"}).status_code == 202
    assert len(outbox) == before + 1  # nothing sent, same answer


# ---- forgot / reset password ----

def test_forgot_and_reset_password(client, signup, outbox):
    alice = signup("alice")
    n = len(outbox)
    r = client.post("/api/auth/forgot-password", json={"email": "ghost@example.com"})
    assert r.status_code == 202 and len(outbox) == n  # no account: same reply, no email

    assert client.post("/api/auth/forgot-password", json={"email": "alice@example.com"}).status_code == 202
    assert len(outbox) == n + 1 and "Reset" in outbox[-1][1]
    token = token_from(outbox)

    weak = client.post("/api/auth/reset-password", json={"token": token, "password": "weak"})
    assert weak.status_code == 422  # and the link still works afterwards
    ok = client.post("/api/auth/reset-password", json={"token": token, "password": "brand-new-pass-9"})
    assert ok.status_code == 200
    assert client.post("/api/auth/reset-password", json={"token": token, "password": "another-pass-9"}).status_code == 400

    assert client.post("/api/auth/login", json={"username": "alice", "password": PASSWORD}).status_code == 401
    assert client.post("/api/auth/login", json={"username": "alice", "password": "brand-new-pass-9"}).status_code == 200
    assert alice.get("/api/auth/me").status_code == 401  # the old session was signed out
    assert "changed" in outbox[-1][1]


def test_expired_reset_link(client, signup, outbox):
    signup("alice")
    client.post("/api/auth/forgot-password", json={"email": "alice@example.com"})
    with SessionLocal() as db:
        t = db.query(AuthToken).filter_by(kind="reset").one()
        t.expires_at = utcnow() - timedelta(minutes=1)
        db.commit()
    r = client.post("/api/auth/reset-password", json={"token": token_from(outbox), "password": "brand-new-pass-9"})
    assert r.status_code == 400


def test_change_password(client, signup):
    phone, laptop = signup("alice"), TestClient(app)
    laptop.post("/api/auth/login", json={"username": "alice", "password": PASSWORD})
    assert phone.post("/api/auth/change-password", json={"current_password": "nope-nope-1", "new_password": "brand-new-pass-9"}).status_code == 400
    ok = phone.post("/api/auth/change-password", json={"current_password": PASSWORD, "new_password": "brand-new-pass-9"})
    assert ok.status_code == 200
    assert phone.get("/api/auth/me").status_code == 200  # this device stays signed in
    assert laptop.get("/api/auth/me").status_code == 401  # others don't


# ---- Google ----

@pytest.fixture
def fake_google(monkeypatch):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
    pub = key.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    public_jwk = {**jwk.construct(pub, "RS256").to_dict(), "kid": "k1", "use": "sig"}
    monkeypatch.setattr(google, "_jwks", lambda: {"keys": [public_jwk]})

    def make(sub="g-123", email="gina@gmail.com", verified=True, aud=None, iss="https://accounts.google.com"):
        claims = {"iss": iss, "aud": aud or settings.google_client_id, "sub": sub, "email": email,
                  "email_verified": verified, "name": "Gina", "exp": int(time.time()) + 600}
        return jwt.encode(claims, priv, algorithm="RS256", headers={"kid": "k1"})
    return make


def test_google_creates_account_and_signs_in_again(client, fake_google):
    r = client.post("/api/auth/google", json={"credential": fake_google()})
    assert r.status_code == 200
    u = r.json()["user"]
    assert u["username"] == "gina" and u["email_verified"] and not u["has_password"] and u["google_linked"]
    again = TestClient(app).post("/api/auth/google", json={"credential": fake_google()})
    assert again.json()["user"]["id"] == u["id"]
    # password login is not possible for a Google-only account
    assert client.post("/api/auth/login", json={"username": "gina", "password": PASSWORD}).status_code == 401


def test_google_rejects_bad_tokens(client, fake_google):
    for cred in (fake_google(aud="someone-elses-client-id"), fake_google(verified=False), fake_google(iss="https://evil.example"), "x" * 40):
        assert client.post("/api/auth/google", json={"credential": cred}).status_code == 401


def test_google_links_existing_verified_account(client, signup, fake_google, outbox):
    signup("gina")
    client.post("/api/auth/verify-email", json={"token": token_from(outbox, 0)})
    other = TestClient(app)
    u = other.post("/api/auth/google", json={"credential": fake_google(email="gina@example.com")}).json()["user"]
    assert u["username"] == "gina" and u["has_password"] is True  # same account, password kept


def test_google_cancels_password_of_unverified_preregistered_account(client, signup, fake_google):
    attacker = signup("victim")  # someone registered the victim's address first and never verified it
    victim = TestClient(app)
    u = victim.post("/api/auth/google", json={"credential": fake_google(email="victim@example.com")}).json()["user"]
    assert u["has_password"] is False and u["email_verified"] is True
    assert attacker.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json={"username": "victim", "password": PASSWORD}).status_code == 401


def test_public_config(client):
    c = client.get("/api/auth/config").json()
    assert c["google_client_id"] == settings.google_client_id and c["github_enabled"] is True
