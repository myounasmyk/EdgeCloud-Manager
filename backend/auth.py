"""Bearer-token, operator and farmer session authentication.

Edge–Cloud calls use Authorization: Bearer <token>.
Browser sessions use an HttpOnly cookie after login.
Farmer data APIs require a farmer session. Operator dashboard APIs require
the service token or an operator/admin session.
"""

from __future__ import annotations

import hashlib
import hmac
import os
from typing import Any

from fastapi import Header, HTTPException, Request, status

from backend.accounts import create_session as store_session
from backend.accounts import drop_session as drop_stored_session
from backend.accounts import get_session, get_user
from backend.config import DASHBOARD_AUTO_LOGIN, require_api_token

SESSION_COOKIE = "edgecloud_session"


def _token() -> str:
    return require_api_token()


def tokens_match(candidate: str) -> bool:
    expected = _token().encode("utf-8")
    given = (candidate or "").encode("utf-8")
    if len(given) != len(expected):
        hmac.compare_digest(expected, expected)
        return False
    return hmac.compare_digest(given, expected)


def create_session(user_id: int | None = None, role: str = "operator") -> str:
    return store_session(user_id, role)


def session_valid(session_id: str | None) -> bool:
    return get_session(session_id) is not None


def drop_session(session_id: str | None) -> None:
    drop_stored_session(session_id)


def client_is_loopback(request: Request) -> bool:
    host = request.client.host if request.client else ""
    return host in {"127.0.0.1", "::1", "localhost", "testclient"}


def demo_accounts_allowed(request: Request) -> bool:
    """Demo buttons and fixed demo passwords work only on a local computer."""
    from backend.config import EDGE_HOST

    if os.getenv("ALLOW_DEMO_ACCOUNTS", "").strip().lower() in {"1", "true", "yes", "on"}:
        return True
    if EDGE_HOST not in {"127.0.0.1", "localhost", "::1"}:
        return False
    return client_is_loopback(request)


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


def current_session(request: Request) -> dict[str, Any] | None:
    return get_session(request.cookies.get(SESSION_COOKIE))


def require_dashboard_auth(request: Request, authorization: str | None = Header(default=None)) -> None:
    """Protect operator dashboard APIs with a bearer token or an operator session."""
    bearer = extract_bearer(authorization)
    if bearer and tokens_match(bearer):
        return
    session = current_session(request)
    if session and session["role"] in {"operator", "admin"}:
        return
    if session and session["role"] == "farmer":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Operator access required")
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")


def require_signed_in(request: Request, authorization: str | None = Header(default=None)) -> None:
    bearer = extract_bearer(authorization)
    if bearer and tokens_match(bearer):
        return
    if current_session(request):
        return
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")


def require_farmer(request: Request) -> dict[str, Any]:
    session = current_session(request)
    if not session or not session.get("user_id"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in required")
    if session["role"] not in {"farmer", "admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Farmer access required")
    user = get_user(int(session["user_id"]))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in required")
    return user


def maybe_auto_login(request: Request) -> str | None:
    """Product pages require a real sign-in. Auto-login is no longer used."""
    return None


def auth_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {_token()}"}


def token_fingerprint() -> str:
    digest = hashlib.sha256(_token().encode("utf-8")).hexdigest()
    return digest[:10]


def public_auth_state(request: Request) -> dict[str, Any]:
    session = current_session(request)
    user = get_user(int(session["user_id"])) if session and session.get("user_id") else None
    return {
        "authenticated": bool(session),
        "auto_login": False,
        "role": session["role"] if session else None,
        "user": user,
        "dashboard_auto_login_configured": bool(DASHBOARD_AUTO_LOGIN),
    }
