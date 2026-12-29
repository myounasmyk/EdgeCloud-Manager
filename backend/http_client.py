"""Shared HTTP client for Edge-to-Cloud calls."""

from __future__ import annotations

import httpx

_CLIENT: httpx.Client | None = None


def get_client() -> httpx.Client:
    global _CLIENT
    if _CLIENT is None or _CLIENT.is_closed:
        _CLIENT = httpx.Client(timeout=30.0, trust_env=False)
    return _CLIENT
