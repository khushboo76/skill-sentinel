"""GitHub OAuth (authorization code flow), used to prove which GitHub account a user owns."""
from urllib.parse import urlencode

import httpx

from ..config import settings

AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"


class OAuthError(Exception):
    """Message is safe to show to the user."""


def redirect_uri() -> str:
    return f"{settings.base_url.rstrip('/')}/api/integrations/github/callback"


def authorize_url(state: str) -> str:
    # read:user is enough for public repos and the contribution graph. No access to private code.
    return AUTHORIZE_URL + "?" + urlencode({
        "client_id": settings.github_client_id, "redirect_uri": redirect_uri(),
        "scope": "read:user", "state": state, "allow_signup": "false",
        # Make GitHub show the account picker instead of silently reusing an
        # already-authenticated GitHub session for this app.
        "prompt": "select_account",
    })


def exchange_code(code: str) -> str:
    try:
        r = httpx.post(TOKEN_URL, headers={"Accept": "application/json"}, timeout=15, data={
            "client_id": settings.github_client_id, "client_secret": settings.github_client_secret,
            "code": code, "redirect_uri": redirect_uri(),
        })
        data = r.json()
    except (httpx.HTTPError, ValueError):
        raise OAuthError("Could not reach GitHub. Try again.")
    if not data.get("access_token"):
        raise OAuthError(data.get("error_description") or "GitHub didn't accept the sign-in. Try again.")
    return data["access_token"]


def fetch_identity(token: str) -> tuple[str, str]:
    """(numeric id, login). The id is what we match on, because logins can be renamed."""
    try:
        r = httpx.get("https://api.github.com/user", timeout=15,
                      headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "User-Agent": "skill-sentinel"})
        r.raise_for_status()
        u = r.json()
        return str(u["id"]), u["login"]
    except (httpx.HTTPError, KeyError, ValueError):
        raise OAuthError("Could not read your GitHub profile. Try again.")
