"""Verifies the ID token Google's sign-in button returns. Needs only GOOGLE_CLIENT_ID."""
import time

import httpx
from jose import JWTError, jwt

from ..config import settings

JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs"
ISSUERS = ("accounts.google.com", "https://accounts.google.com")
_cache: dict = {"jwks": None, "at": 0.0}


class GoogleAuthError(Exception):
    """Message is safe to show to the user."""


def _jwks() -> dict:
    if _cache["jwks"] is None or time.time() - _cache["at"] > 3600:
        try:
            r = httpx.get(JWKS_URL, timeout=10)
            r.raise_for_status()
        except httpx.HTTPError:
            raise GoogleAuthError("Could not reach Google to verify your sign-in. Try again.")
        _cache.update(jwks=r.json(), at=time.time())
    return _cache["jwks"]


def verify_credential(credential: str) -> dict:
    if not settings.google_client_id:
        raise GoogleAuthError("Google sign-in isn't set up on this server.")
    try:
        claims = jwt.decode(credential, _jwks(), algorithms=["RS256"], audience=settings.google_client_id,
                            options={"verify_at_hash": False})
    except JWTError:
        raise GoogleAuthError("Google sign-in failed. Please try again.")
    if claims.get("iss") not in ISSUERS:
        raise GoogleAuthError("Google sign-in failed. Please try again.")
    if str(claims.get("email_verified")).lower() != "true" or not claims.get("email") or not claims.get("sub"):
        raise GoogleAuthError("Your Google email isn't verified, so it can't be used to sign in.")
    return {"sub": claims["sub"], "email": claims["email"].lower(), "name": claims.get("name")}
