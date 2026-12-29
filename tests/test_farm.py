"""Farmer product accounts, private farm data, checks and access control."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from backend.csv_import import parse_readings_csv
from backend.edge_app import app
from backend.farmer_advice import advice_from_result
from backend.passwords import hash_password, verify_password

TOKEN = "test-token-edgecloud-manager"


def _signup(client: TestClient, username: str) -> str:
    unique = f"{username}_{uuid.uuid4().hex[:8]}"
    response = client.post(
        "/api/auth/signup",
        json={"username": unique, "password": "password1", "display_name": username},
    )
    assert response.status_code == 200, response.text
    return unique


def test_password_hash_round_trip():
    stored = hash_password("password1")
    assert stored != "password1"
    assert verify_password("password1", stored)
    assert not verify_password("wrong-pass", stored)


def test_csv_accepts_common_column_names():
    parsed = parse_readings_csv(b"Timestamp,Soil Moisture,Temp,RH,Rain\n2026-04-01,0.16,30,55,0\n")
    assert parsed["rows"][0]["moisture"] == 0.16
    assert parsed["rows"][0]["temperature"] == 30
    assert parsed["rows"][0]["humidity"] == 55


def test_csv_rejects_missing_reading_columns():
    try:
        parse_readings_csv(b"foo,bar\n1,2\n")
    except ValueError as exc:
        assert "No reading columns" in str(exc)
    else:
        raise AssertionError("expected validation error")


def test_disease_advice_stays_cautious():
    advice = advice_from_result("W4", {"prediction": "Tomato_Late_blight", "confidence": 0.4})
    assert advice["level"] == "watch"
    assert "not a diagnosis" in advice["caution"].lower()


def test_signup_login_and_private_fields():
    owner = TestClient(app)
    other = TestClient(app)
    _signup(owner, "farmer_one")
    farm = owner.post("/api/farm", json={"name": "Home farm", "location": "Village"})
    assert farm.status_code == 200
    field = owner.post("/api/farm/fields", json={"name": "Canal field", "crop": "wheat"})
    assert field.status_code == 200
    field_id = field.json()["id"]
    reading = owner.post("/api/farm/readings", json={"field_id": field_id, "moisture": 0.12, "temperature": 31})
    assert reading.status_code == 200

    _signup(other, "farmer_two")
    denied = other.get(f"/api/farm/fields/{field_id}")
    assert denied.status_code == 404
    home = other.get("/api/farm/home")
    assert home.status_code == 200
    assert home.json()["fields"] == []


def test_farmer_cannot_open_operator_apis():
    client = TestClient(app)
    _signup(client, "farmer_three")
    assert client.get("/api/status").status_code == 403
    operator = TestClient(app)
    login = operator.post("/api/login", json={"username": "operator", "password": "operator-demo"})
    assert login.status_code == 200
    assert operator.get("/api/status").status_code == 200


def test_demo_farmer_can_run_a_water_check_through_placement():
    client = TestClient(app)
    demo = client.post("/api/auth/demo")
    assert demo.status_code == 200
    home = client.get("/api/farm/home").json()
    assert home["sample_data"] is True
    field_id = home["fields"][0]["id"]
    check = client.post("/api/farm/checks", json={"field_id": field_id, "question": "water"})
    assert check.status_code == 200, check.text
    body = check.json()
    assert body["advice"]["code"] in {"water_yes", "water_no"}
    assert body["ran_on"] in {"EDGE", "CLOUD"}
    assert body["sample_data"] is True


def test_sensor_token_can_write_only_its_field():
    client = TestClient(app)
    _signup(client, "farmer_sensor")
    client.post("/api/farm", json={"name": "Sensor farm", "location": "Town"})
    field = client.post("/api/farm/fields", json={"name": "Plot A", "crop": "maize"}).json()
    device = client.post("/api/farm/devices", json={"field_id": field["id"], "name": "Probe"}).json()
    sensor = TestClient(app)
    saved = sensor.post(
        "/api/sensor/readings",
        headers={"X-Device-Token": device["token"]},
        json={"moisture": 0.19, "temperature": 27},
    )
    assert saved.status_code == 200
    rejected = sensor.post("/api/sensor/readings", json={"moisture": 0.2})
    assert rejected.status_code == 401


def test_pages_and_template_are_available():
    client = TestClient(app)
    home = client.get("/")
    assert home.status_code == 200
    assert "Open demo farm" in home.text
    operator = client.get("/operator")
    assert operator.status_code == 200
    assert "Operator sign in" in operator.text
    demo = client.post("/api/auth/demo")
    assert demo.status_code == 200
    template = client.get("/api/farm/csv-template")
    assert template.status_code == 200
    assert "moisture" in template.text
