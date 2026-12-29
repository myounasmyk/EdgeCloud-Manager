"""Shared test setup. The API token is injected before the apps are imported."""

from __future__ import annotations

import os

os.environ.setdefault("EDGECLOUD_API_TOKEN", "test-token-edgecloud-manager")
os.environ.setdefault("DASHBOARD_AUTO_LOGIN", "0")
os.environ.setdefault("NETWORK_MODE", "software")
os.environ.setdefault("NODE_METRICS", "process")
os.environ.setdefault("EDGE_SLOWDOWN_FACTOR", "1")
os.environ.setdefault("EDGE_HOST", "127.0.0.1")
os.environ.setdefault("CLOUD_HOST", "127.0.0.1")
