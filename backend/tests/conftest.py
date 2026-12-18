import os
import tempfile

# Must be set before the app is imported.
os.environ.update({
    "DATABASE_URL": f"sqlite:///{tempfile.mkdtemp()}/test.db",
    "SECRET_KEY": "test-secret-key-for-the-test-suite-only-1234",
    "GOOGLE_CLIENT_ID": "test-client.apps.googleusercontent.com",
    "GITHUB_CLIENT_ID": "gh-client", "GITHUB_CLIENT_SECRET": "gh-secret",
    "BASE_URL": "http://localhost:5173",
    "RESEND_API_KEY": "",
})

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import ratelimit  # noqa: E402
from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services import email as mail  # noqa: E402

PASSWORD = "secret-pass-1"


@pytest.fixture(autouse=True)
def fresh_state():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    ratelimit.reset()
    yield


@pytest.fixture
def client():
    """Anonymous client."""
    return TestClient(app)


@pytest.fixture
def outbox(monkeypatch):
    """Every email the app tries to send, as (to, subject, text)."""
    sent = []
    monkeypatch.setattr(mail, "send_email", lambda to, subject, text, html=None: sent.append((to, subject, text)))
    return sent


@pytest.fixture
def signup(outbox):
    """Creates a user and returns a client that is signed in as them (each user gets their own cookie jar)."""
    def _signup(name="alice"):
        c = TestClient(app)
        r = c.post("/api/auth/signup", json={"username": name, "email": f"{name}@example.com", "password": PASSWORD})
        assert r.status_code == 201, r.text
        return c
    return _signup


def token_from(outbox, index=-1):
    import re
    return re.search(r"token=([\w-]+)", outbox[index][2]).group(1)
