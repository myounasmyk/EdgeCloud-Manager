"""Start Edge and Cloud on temporary ports and exercise a real placement."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import httpx
import pytest

ROOT = Path(__file__).resolve().parent.parent
EDGE_PORT = 18000
CLOUD_PORT = 18001
TOKEN = "integration-token-edgecloud"


def _wait(url: str, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    last = None
    with httpx.Client(timeout=1.0, trust_env=False) as client:
        while time.time() < deadline:
            try:
                response = client.get(url)
                if response.status_code == 200:
                    return
            except httpx.HTTPError as exc:
                last = exc
            time.sleep(0.2)
    raise RuntimeError(f"service did not start: {url} ({last})")


@pytest.fixture(scope="module")
def services():
    env = os.environ.copy()
    env["EDGECLOUD_API_TOKEN"] = TOKEN
    env["EDGE_PORT"] = str(EDGE_PORT)
    env["CLOUD_PORT"] = str(CLOUD_PORT)
    env["CLOUD_URL"] = f"http://127.0.0.1:{CLOUD_PORT}"
    env["EDGE_HOST"] = "127.0.0.1"
    env["CLOUD_HOST"] = "127.0.0.1"
    env["DASHBOARD_AUTO_LOGIN"] = "0"
    env["NETWORK_MODE"] = "software"
    env["NODE_METRICS"] = "process"
    env["EDGE_CPU_AFFINITY"] = ""
    env["PYTHONPATH"] = str(ROOT)
    cloud = subprocess.Popen([sys.executable, "-m", "backend.cloud_app"], cwd=ROOT, env=env)
    edge = subprocess.Popen([sys.executable, "-m", "backend.edge_app"], cwd=ROOT, env=env)
    try:
        _wait(f"http://127.0.0.1:{CLOUD_PORT}/health")
        _wait(f"http://127.0.0.1:{EDGE_PORT}/health")
        yield
    finally:
        for proc in (edge, cloud):
            proc.send_signal(signal.SIGTERM)
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()


def test_live_cloud_receives_payload_and_edge_places_workload(services):
    headers = {"Authorization": f"Bearer {TOKEN}"}
    edge = f"http://127.0.0.1:{EDGE_PORT}"
    cloud = f"http://127.0.0.1:{CLOUD_PORT}"
    with httpx.Client(timeout=30.0, trust_env=False, headers=headers) as client:
        assert client.get(f"{cloud}/metrics").status_code == 200
        status = client.get(f"{edge}/api/status")
        assert status.status_code == 200
        assert status.json()["network"]["connectivity"] == 1

        decided = client.post(
            f"{edge}/api/decide",
            json={"workload_type": "W2", "size_class": "small", "urgency": "high", "strategy": "cloud_only"},
        )
        assert decided.status_code == 200
        assert decided.json()["recommendation"]["location"] == "CLOUD"

        placed = client.post(
            f"{edge}/api/workloads",
            json={
                "workload_type": "W3",
                "size_class": "small",
                "urgency": "medium",
                "strategy": "cloud_only",
                "confirm": False,
                "seed": 44,
            },
        )
        assert placed.status_code == 200
        execution = placed.json()["execution"]
        assert execution["location"] == "CLOUD"
        assert execution["success"] is True
        assert execution["data_transfer_bytes"] > 1000
        assert execution["cloud_received_bytes"] > 1000

        client.post(f"{edge}/api/network", json={"preset": "disconnected"}).raise_for_status()
        fallback = client.post(
            f"{edge}/api/workloads",
            json={"workload_type": "W2", "size_class": "small", "urgency": "high", "strategy": "cloud_only", "confirm": False},
        )
        assert fallback.status_code == 200
        assert fallback.json()["recommendation"]["location"] == "EDGE"
        assert fallback.json()["execution"]["location"] == "EDGE"
        client.post(f"{edge}/api/network", json={"preset": "normal"}).raise_for_status()


def test_confirmation_holds_execution_until_operator_confirms(services):
    headers = {"Authorization": f"Bearer {TOKEN}"}
    edge = f"http://127.0.0.1:{EDGE_PORT}"
    with httpx.Client(timeout=30.0, trust_env=False, headers=headers) as client:
        pending = client.post(
            f"{edge}/api/workloads",
            json={
                "workload_type": "W1",
                "size_class": "small",
                "urgency": "low",
                "strategy": "edge_only",
                "confirm": True,
                "seed": 8,
            },
        )
        assert pending.status_code == 200
        body = pending.json()
        assert body["pending_confirmation"] is True
        assert body["execution"] is None
        confirmed = client.post(f"{edge}/api/decisions/{body['decision_id']}/confirm", json={"location": "EDGE"})
        assert confirmed.status_code == 200
        confirmed_body = confirmed.json()
        assert confirmed_body["execution"]["location"] == "EDGE"
        assert confirmed_body["execution"]["completion_ms"] > 0
        assert confirmed_body["explanation"]
