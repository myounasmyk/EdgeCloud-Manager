"""Bearer-token and dashboard-session authentication.

Edge–Cloud calls use Authorization: Bearer <token>.
The browser dashboard uses an HttpOnly session cookie after login.
The token itself is read from the environment, never from source code.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from typing import Any

from fastapi import Header, HTTPException, Request, status

from backend.config import DASHBOARD_AUTO_LOGIN, require_api_token

SESSION_COOKIE = "edgecloud_session"
_SESSIONS: dict[str, float] = {}
_SESSION_TTL_SEC = 12 * 60 * 60


def _token() -> str:
    return require_api_token()


def tokens_match(candidate: str) -> bool:
    expected = _token().encode("utf-8")
    given = (candidate or "").encode("utf-8")
    if len(given) != len(expected):
        # compare_digest requires equal length; still do a dummy compare.
        hmac.compare_digest(expected, expected)
        return False
    return hmac.compare_digest(given, expected)


def _purge_sessions() -> None:
    now = time.time()
    expired = [key for key, expiry in _SESSIONS.items() if expiry < now]
    for key in expired:
        _SESSIONS.pop(key, None)


def create_session() -> str:
    _purge_sessions()
    session_id = secrets.token_urlsafe(32)
    _SESSIONS[session_id] = time.time() + _SESSION_TTL_SEC
    return session_id


def session_valid(session_id: str | None) -> bool:
    if not session_id:
        return False
    _purge_sessions()
    expiry = _SESSIONS.get(session_id)
    return bool(expiry and expiry >= time.time())


def drop_session(session_id: str | None) -> None:
    if session_id:
        _SESSIONS.pop(session_id, None)


def client_is_loopback(request: Request) -> bool:
    host = request.client.host if request.client else ""
    return host in {"127.0.0.1", "::1", "localhost", "testclient"}


def extract_bearer(authorization: str | None) -> str | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    return authorization.split(" ", 1)[1].strip()


def require_token(authorization: str | None = Header(default=None)) -> None:
    """Protect Edge–Cloud service endpoints."""
    token = extract_bearer(authorization)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    if not tokens_match(token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid bearer token")


def require_dashboard_auth(request: Request, authorization: str | None = Header(default=None)) -> None:
    """Protect dashboard control APIs with a bearer token or a login session."""
    bearer = extract_bearer(authorization)
    if bearer and tokens_match(bearer):
        return
    if session_valid(request.cookies.get(SESSION_COOKIE)):
        return
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")


def maybe_auto_login(request: Request) -> str | None:
    """Allow a loopback demo to open the dashboard without typing the token."""
    if not DASHBOARD_AUTO_LOGIN or not client_is_loopback(request):
        return None
    if session_valid(request.cookies.get(SESSION_COOKIE)):
        return None
    return create_session()


def auth_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {_token()}"}


def token_fingerprint() -> str:
    """Non-reversible identifier so logs can confirm which token is loaded."""
    digest = hashlib.sha256(_token().encode("utf-8")).hexdigest()
    return digest[:10]


def public_auth_state(request: Request) -> dict[str, Any]:
    authenticated = session_valid(request.cookies.get(SESSION_COOKIE))
    return {
        "authenticated": authenticated,
        "auto_login": bool(DASHBOARD_AUTO_LOGIN and client_is_loopback(request)),
    }
