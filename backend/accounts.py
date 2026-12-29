"""User accounts, persistent sessions and local demo users."""

from __future__ import annotations

import secrets
import time
from typing import Any

from backend.db import get_conn, utc_now
from backend.passwords import hash_password, hash_token, verify_password

SESSION_TTL_SEC = 12 * 60 * 60
DEMO_FARMER_USERNAME = "demo"
DEMO_FARMER_PASSWORD = "demo-farm"
DEMO_OPERATOR_USERNAME = "operator"
DEMO_OPERATOR_PASSWORD = "operator-demo"


def _user_from_row(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "username": row["username"],
        "display_name": row["display_name"],
        "role": row["role"],
        "language": row["language"],
        "units": row["units"],
    }


def get_user_by_username(username: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE username=?", (username.strip().lower(),)).fetchone()
    return dict(row) if row else None


def get_user(user_id: int) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    return _user_from_row(row) if row else None


def create_user(username: str, password: str, display_name: str, role: str = "farmer") -> dict[str, Any]:
    username = username.strip().lower()
    if not username or len(username) < 3:
        raise ValueError("Choose a username with at least 3 characters.")
    if len(password) < 8:
        raise ValueError("Choose a password with at least 8 characters.")
    if role not in {"farmer", "operator", "admin"}:
        raise ValueError("Unknown role")
    if get_user_by_username(username):
        raise ValueError("That username is already taken.")
    with get_conn() as conn:
        cursor = conn.execute(
            """
            INSERT INTO users(username, password_hash, display_name, role, language, units, created_at)
            VALUES (?, ?, ?, ?, 'en', 'metric', ?)
            """,
            (username, hash_password(password), display_name.strip() or username, role, utc_now()),
        )
        user_id = int(cursor.lastrowid)
    user = get_user(user_id)
    assert user is not None
    return user


def change_password(user_id: int, current_password: str, new_password: str) -> None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
    if not row or not verify_password(current_password, row["password_hash"]):
        raise ValueError("The current password is not correct.")
    if len(new_password) < 8:
        raise ValueError("Choose a password with at least 8 characters.")
    with get_conn() as conn:
        conn.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_password(new_password), user_id))


def authenticate(username: str, password: str) -> dict[str, Any] | None:
    row = get_user_by_username(username)
    if not row or not verify_password(password, row["password_hash"]):
        return None
    return _user_from_row(row)


def update_profile(user_id: int, display_name: str | None = None, language: str | None = None, units: str | None = None) -> dict[str, Any]:
    user = get_user(user_id)
    if not user:
        raise ValueError("User not found")
    language = language or user["language"]
    units = units or user["units"]
    if language not in {"en", "ur"}:
        raise ValueError("Language must be English or Urdu.")
    if units not in {"metric", "imperial"}:
        raise ValueError("Units must be metric or imperial.")
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET display_name=?, language=?, units=? WHERE id=?",
            ((display_name or user["display_name"]).strip(), language, units, user_id),
        )
    updated = get_user(user_id)
    assert updated is not None
    return updated


def create_session(user_id: int | None, role: str) -> str:
    session_id = secrets.token_urlsafe(32)
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO sessions(id, user_id, role, expires_at, created_at) VALUES (?, ?, ?, ?, ?)",
            (session_id, user_id, role, time.time() + SESSION_TTL_SEC, utc_now()),
        )
    return session_id


def get_session(session_id: str | None) -> dict[str, Any] | None:
    if not session_id:
        return None
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        if not row:
            return None
        if float(row["expires_at"]) < time.time():
            conn.execute("DELETE FROM sessions WHERE id=?", (session_id,))
            return None
    return dict(row)


def drop_session(session_id: str | None) -> None:
    if not session_id:
        return
    with get_conn() as conn:
        conn.execute("DELETE FROM sessions WHERE id=?", (session_id,))


def ensure_demo_users() -> None:
    if not get_user_by_username(DEMO_FARMER_USERNAME):
        create_user(DEMO_FARMER_USERNAME, DEMO_FARMER_PASSWORD, "Demo farmer", "farmer")
    if not get_user_by_username(DEMO_OPERATOR_USERNAME):
        create_user(DEMO_OPERATOR_USERNAME, DEMO_OPERATOR_PASSWORD, "Demo operator", "operator")
    farmer = get_user_by_username(DEMO_FARMER_USERNAME)
    if farmer:
        from backend.farm_store import ensure_demo_farm

        ensure_demo_farm(int(farmer["id"]))


def new_device_token() -> tuple[str, str]:
    token = secrets.token_urlsafe(24)
    return token, hash_token(token)
