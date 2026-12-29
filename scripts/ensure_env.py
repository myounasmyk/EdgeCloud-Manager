"""Create a local .env file with a random API token when one does not exist."""

from __future__ import annotations

import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"
EXAMPLE_PATH = ROOT / ".env.example"


def ensure_env(local_demo: bool = True) -> Path:
    if ENV_PATH.exists():
        return ENV_PATH
    token = secrets.token_urlsafe(24)
    lines = [
        "# Generated for this machine. Do not commit this file.",
        f"EDGECLOUD_API_TOKEN={token}",
        "EDGE_HOST=127.0.0.1",
        "EDGE_PORT=8000",
        "CLOUD_HOST=127.0.0.1",
        "CLOUD_PORT=8001",
        "CLOUD_URL=http://127.0.0.1:8001",
        "NETWORK_MODE=software",
        "NODE_METRICS=process",
        "EDGE_CPU_AFFINITY=0",
        "EDGE_COMPUTE_PASSES=1",
        "EDGE_SLOWDOWN_FACTOR=3.803030303030303",
        "EDGE_MEMORY_BUDGET_MB=1024",
        "DASHBOARD_AUTO_LOGIN=1" if local_demo else "DASHBOARD_AUTO_LOGIN=0",
        "REQUIRE_CONFIRMATION=0",
        "",
    ]
    ENV_PATH.write_text("\n".join(lines), encoding="utf-8")
    if not EXAMPLE_PATH.exists():
        EXAMPLE_PATH.write_text(
            "\n".join(
                [
                    "EDGECLOUD_API_TOKEN=replace-with-a-long-random-token",
                    "EDGE_HOST=127.0.0.1",
                    "CLOUD_HOST=127.0.0.1",
                    "CLOUD_URL=http://127.0.0.1:8001",
                    "NETWORK_MODE=software",
                    "NODE_METRICS=process",
                    "DASHBOARD_AUTO_LOGIN=1",
                    "",
                ]
            ),
            encoding="utf-8",
        )
    return ENV_PATH


if __name__ == "__main__":
    path = ensure_env()
    print(f"Environment file ready: {path}")
