"""API tests using FastAPI TestClient. Cloud is not required for these checks."""

from fastapi.testclient import TestClient

from backend.edge_app import app

TOKEN = "test-token-edgecloud-manager"


def test_health_is_public():
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["role"] == "edge"


def test_status_requires_authentication():
    client = TestClient(app)
    response = client.get("/api/status")
    assert response.status_code == 401


def test_metrics_reject_missing_and_wrong_tokens():
    client = TestClient(app)
    assert client.get("/metrics").status_code == 401
    assert client.get("/metrics", headers={"Authorization": "Bearer wrong-token"}).status_code == 401
    ok = client.get("/metrics", headers={"Authorization": f"Bearer {TOKEN}"})
    assert ok.status_code == 200
    assert "cpu" in ok.json()


def test_login_and_decide_with_session():
    client = TestClient(app)
    denied = client.post("/api/login", json={"token": "nope"})
    assert denied.status_code == 401
    login = client.post("/api/login", json={"token": TOKEN})
    assert login.status_code == 200
    decided = client.post(
        "/api/decide",
        json={"workload_type": "W2", "size_class": "small", "urgency": "high", "strategy": "rule_based"},
    )
    assert decided.status_code == 200
    body = decided.json()
    assert body["recommendation"]["location"] in {"EDGE", "CLOUD"}
    assert "Recommended Location:" in body["recommendation"]["explanation"]


def test_strategy_selection_and_edge_only_execution():
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {TOKEN}"}
    selected = client.post("/api/strategy", headers=headers, json={"strategy": "edge_only", "require_confirmation": False})
    assert selected.status_code == 200
    placed = client.post(
        "/api/workloads",
        headers=headers,
        json={"workload_type": "W1", "size_class": "small", "urgency": "medium", "strategy": "edge_only", "confirm": False},
    )
    assert placed.status_code == 200
    body = placed.json()
    assert body["execution"]["location"] == "EDGE"
    assert body["execution"]["success"] is True
    assert "payload" not in body["workload"]
    assert body["workload"]["dataset_id"] == "farmkit-weather"
    assert body["execution"]["result"]["samples"] > 0


def test_dataset_catalog_and_sample_preview():
    client = TestClient(app)
    headers = {"Authorization": f"Bearer {TOKEN}"}
    catalog = client.get("/api/datasets", headers=headers)
    assert catalog.status_code == 200
    ids = {item["id"] for item in catalog.json()["datasets"]}
    assert {"farmkit-weather", "plantvillage", "uci-paddy", "maizemask-uav"} <= ids
    samples = client.get("/api/samples", headers=headers, params={"workload_type": "W4"})
    assert samples.status_code == 200
    sample_id = samples.json()["samples"][0]["id"]
    preview = client.get(f"/api/samples/{sample_id}/preview", headers=headers)
    assert preview.status_code == 200
    assert preview.headers["content-type"].startswith("image/")
