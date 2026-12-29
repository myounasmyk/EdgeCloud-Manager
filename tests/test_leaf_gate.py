"""Leaf-photo gate for farmer and operator uploads."""

from __future__ import annotations

import io
import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from backend.edge_app import app
from backend.leaf_gate import LEAF_PHOTO_REQUIRED, inspect_leaf_image

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "leaf_gate"
TOKEN = "test-token-edgecloud-manager"


def _leaf_bytes() -> bytes:
    path = next((ROOT / "data" / "samples" / "plantvillage").glob("Tomato___Late_blight*.JPG"))
    return path.read_bytes()


def _jpeg_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG")
    return buffer.getvalue()


def test_leaf_gate_accepts_a_diseased_leaf_and_rejects_non_leaves():
    leaf = Image.open(io.BytesIO(_leaf_bytes()))
    assert inspect_leaf_image(leaf)["accepted"] is True
    for name in ("car.jpg", "green_car.jpg", "receipt.jpg"):
        assert inspect_leaf_image(Image.open(FIXTURES / name))["accepted"] is False
    blank = Image.new("RGB", (240, 240), (255, 255, 255))
    assert inspect_leaf_image(blank)["accepted"] is False


def test_farmer_non_leaf_upload_is_rejected_without_a_check_or_alert():
    client = TestClient(app)
    username = f"leaf_gate_{uuid.uuid4().hex[:8]}"
    signup = client.post("/api/auth/signup", json={"username": username, "password": "password1", "display_name": "Leaf"})
    assert signup.status_code == 200
    client.post("/api/farm", json={"name": "Leaf farm", "location": "Town"})
    field = client.post("/api/farm/fields", json={"name": "South plot", "crop": "tomato"}).json()
    before = client.get("/api/farm/history").json()["checks"]
    alerts_before = client.get("/api/farm/alerts").json()["alerts"]

    rejected = client.post(
        "/api/farm/photos",
        data={"field_id": str(field["id"]), "question": "sick"},
        files={"file": ("car.jpg", (FIXTURES / "car.jpg").read_bytes(), "image/jpeg")},
    )
    assert rejected.status_code == 400
    assert rejected.json()["detail"] == LEAF_PHOTO_REQUIRED

    accepted = client.post(
        "/api/farm/photos",
        data={"field_id": str(field["id"]), "question": "sick"},
        files={"file": ("leaf.jpg", _leaf_bytes(), "image/jpeg")},
    )
    assert accepted.status_code == 200, accepted.text

    assert client.get("/api/farm/history").json()["checks"] == before
    assert client.get("/api/farm/alerts").json()["alerts"] == alerts_before


def test_operator_w4_upload_rejects_a_non_leaf_photo():
    client = TestClient(app)
    login = client.post("/api/login", json={"token": TOKEN})
    assert login.status_code == 200
    rejected = client.post(
        "/api/uploads",
        data={"workload_type": "W4"},
        files={"file": ("green_car.jpg", (FIXTURES / "green_car.jpg").read_bytes(), "image/jpeg")},
    )
    assert rejected.status_code == 400
    assert LEAF_PHOTO_REQUIRED in rejected.text

    blank = client.post(
        "/api/uploads",
        data={"workload_type": "W4"},
        files={"file": ("blank.jpg", _jpeg_bytes(Image.new("RGB", (180, 180), (20, 20, 20))), "image/jpeg")},
    )
    assert blank.status_code == 400
    assert LEAF_PHOTO_REQUIRED in blank.text
