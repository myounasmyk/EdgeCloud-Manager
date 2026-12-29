"""Shared helpers for scripts that call the running Edge and Cloud services."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import require_api_token  # noqa: E402


def auth_headers() -> dict[str, str]:
    return {"Authorization": f"Bearer {require_api_token()}"}


def client(timeout: float = 60.0) -> httpx.Client:
    return httpx.Client(timeout=timeout, trust_env=False, headers=auth_headers())


def edge_url() -> str:
    port = os.getenv("EDGE_PORT", "8000")
    return os.getenv("EDGE_URL", f"http://127.0.0.1:{port}")
