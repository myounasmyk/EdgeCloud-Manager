"""Farmer-facing unit conversion and demo-account limits."""

from fastapi.testclient import TestClient

from backend.auth import demo_accounts_allowed
from backend.edge_app import app
from backend.units import moisture_percent, normalize_moisture, validate_reading


def test_moisture_percent_round_trip():
    assert normalize_moisture(15) == 0.15
    assert normalize_moisture(0.15) == 0.15
    assert moisture_percent(0.15) == 15.0


def test_reading_ranges_are_checked():
    try:
        validate_reading(humidity=140)
    except ValueError as exc:
        assert "Humidity" in str(exc)
    else:
        raise AssertionError("expected humidity validation")


def test_demo_login_works_on_the_local_test_client():
    client = TestClient(app)
    assert client.get("/api/auth/options").json()["demo_available"] is True
    assert client.post("/api/auth/demo").status_code == 200


def test_demo_helper_blocks_a_public_host(monkeypatch):
    class FakeClient:
        host = "127.0.0.1"

    class FakeRequest:
        client = FakeClient()

    monkeypatch.setattr("backend.config.EDGE_HOST", "0.0.0.0")
    monkeypatch.delenv("ALLOW_DEMO_ACCOUNTS", raising=False)
    assert demo_accounts_allowed(FakeRequest()) is False
