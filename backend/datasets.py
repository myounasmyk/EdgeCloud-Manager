"""Catalog and loaders for the real sample datasets shipped with the prototype."""

from __future__ import annotations

import csv
import json
import uuid
from functools import lru_cache
from pathlib import Path
from typing import Any

from backend.config import SAMPLES_DIR, UPLOADS_DIR, ensure_directories

DATASET_INFO = [
    {
        "id": "farmkit-weather",
        "title": "UC Merced FarmKit weather station",
        "workload_types": ["W1"],
        "license": "CC BY 4.0",
        "file": "weather_station.csv",
    },
    {
        "id": "farmkit-soil-moisture",
        "title": "UC Merced FarmKit soil moisture",
        "workload_types": ["W2"],
        "license": "CC BY 4.0",
        "file": "soil_moisture.csv",
    },
    {
        "id": "farmkit-irrigation",
        "title": "UC Merced FarmKit pump-site irrigation",
        "workload_types": ["W2"],
        "license": "CC BY 4.0",
        "file": "irrigation_pump.csv",
    },
    {
        "id": "plantvillage",
        "title": "PlantVillage leaf images",
        "workload_types": ["W3", "W4"],
        "license": "CC BY-SA 3.0",
        "file": "plantvillage/manifest.json",
    },
    {
        "id": "uci-paddy",
        "title": "UCI Paddy Dataset",
        "workload_types": ["W5"],
        "license": "CC BY 4.0",
        "file": "paddy_fields.csv",
    },
    {
        "id": "farmkit-soil-samples",
        "title": "UC Merced FarmKit soil lab samples",
        "workload_types": ["W5"],
        "license": "CC BY 4.0",
        "file": "soil_samples.csv",
    },
    {
        "id": "maizemask-uav",
        "title": "MaizeMask UAV field tiles",
        "workload_types": ["W6"],
        "license": "CC BY 4.0",
        "file": "uav",
    },
    {
        "id": "nuwins-hawaii-rural",
        "title": "NUWiNS Hawaii rural 4G/5G traces",
        "workload_types": [],
        "license": "CC BY 4.0",
        "file": "network_presets.json",
    },
]


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = []
        for row in reader:
            rows.append({(key or "").strip(): (value or "").strip() for key, value in row.items()})
        return rows


@lru_cache(maxsize=1)
def weather_rows() -> tuple[dict[str, str], ...]:
    return tuple(_read_csv(SAMPLES_DIR / "weather_station.csv"))


@lru_cache(maxsize=1)
def moisture_rows() -> tuple[dict[str, str], ...]:
    primary = _read_csv(SAMPLES_DIR / "soil_moisture.csv")
    dry_path = SAMPLES_DIR / "soil_moisture_dry_probe.csv"
    dry = _read_csv(dry_path) if dry_path.exists() else []
    return tuple(primary + dry)


@lru_cache(maxsize=1)
def irrigation_rows() -> tuple[dict[str, str], ...]:
    return tuple(_read_csv(SAMPLES_DIR / "irrigation_pump.csv"))


@lru_cache(maxsize=1)
def paddy_rows() -> tuple[dict[str, str], ...]:
    return tuple(_read_csv(SAMPLES_DIR / "paddy_fields.csv"))


@lru_cache(maxsize=1)
def soil_sample_rows() -> tuple[dict[str, str], ...]:
    path = SAMPLES_DIR / "soil_samples.csv"
    return tuple(_read_csv(path)) if path.exists() else tuple()


@lru_cache(maxsize=1)
def plantvillage_manifest() -> tuple[dict[str, Any], ...]:
    path = SAMPLES_DIR / "plantvillage" / "manifest.json"
    return tuple(json.loads(path.read_text(encoding="utf-8")))


def sample_slug(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in name)


def uav_images() -> list[Path]:
    folder = SAMPLES_DIR / "uav"
    return sorted(folder.glob("*.jpg"))


def list_datasets() -> list[dict[str, Any]]:
    catalog = []
    for item in DATASET_INFO:
        path = SAMPLES_DIR / item["file"]
        catalog.append({**item, "available": path.exists()})
    return catalog


def list_samples(workload_type: str | None = None) -> list[dict[str, Any]]:
    samples: list[dict[str, Any]] = []
    weather = [row for row in weather_rows() if row.get("measurement_type") == "temperature"]
    for index in range(0, max(1, len(weather) - 20), 40):
        samples.append(
            {
                "id": f"weather-{index}",
                "dataset_id": "farmkit-weather",
                "workload_type": "W1",
                "label": f"Weather temperature reading {index + 1}",
                "kind": "table",
            }
        )
    moisture = [
        row
        for row in moisture_rows()
        if row.get("measurement_type") == "water-content" and row.get("depth_cm") == "7.5"
    ]
    for index in range(0, max(1, len(moisture) - 20), 40):
        sensor = moisture[min(index, len(moisture) - 1)].get("sensor_name", "soil probe")
        samples.append(
            {
                "id": f"moisture-{index}",
                "dataset_id": "farmkit-soil-moisture",
                "workload_type": "W2",
                "label": f"{sensor}, 7.5 cm, reading {index + 1}",
                "kind": "table",
            }
        )
    for item in plantvillage_manifest():
        slug = sample_slug(Path(item["file"]).stem)
        samples.append(
            {
                "id": f"leaf-{slug}",
                "dataset_id": "plantvillage",
                "workload_type": "W3",
                "label": item.get("class") or item["file"],
                "kind": "image",
                "file": item["file"],
                "preview_url": f"/api/samples/leaf-{slug}/preview",
            }
        )
        samples.append(
            {
                "id": f"disease-{slug}",
                "dataset_id": "plantvillage",
                "workload_type": "W4",
                "label": item.get("class") or item["file"],
                "kind": "image",
                "file": item["file"],
                "preview_url": f"/api/samples/disease-{slug}/preview",
                "true_label": item.get("model_label"),
            }
        )
    paddy = paddy_rows()
    for index in range(0, max(1, len(paddy) - 50), 200):
        samples.append(
            {
                "id": f"paddy-{index}",
                "dataset_id": "uci-paddy",
                "workload_type": "W5",
                "label": f"Paddy fields {index + 1}-{min(len(paddy), index + 200)}",
                "kind": "table",
            }
        )
    for path in uav_images():
        samples.append(
            {
                "id": f"uav-{path.stem}",
                "dataset_id": "maizemask-uav",
                "workload_type": "W6",
                "label": path.name,
                "kind": "image",
                "preview_url": f"/api/samples/uav-{path.stem}/preview",
            }
        )
    if workload_type:
        samples = [item for item in samples if item["workload_type"] == workload_type]
    return samples


def sample_by_id(sample_id: str) -> dict[str, Any]:
    for item in list_samples():
        if item["id"] == sample_id:
            return item
    raise KeyError(sample_id)


def samples_for(workload_type: str) -> list[dict[str, Any]]:
    return list_samples(workload_type)


def choose_sample(workload_type: str, seed: int, sample_id: str | None = None) -> dict[str, Any]:
    options = samples_for(workload_type)
    if not options:
        raise FileNotFoundError(f"No shipped samples for {workload_type}")
    if sample_id:
        chosen = sample_by_id(sample_id)
        if chosen["workload_type"] != workload_type:
            raise ValueError("Sample does not belong to this workload")
        return chosen
    return options[int(seed) % len(options)]


def image_path_for_sample(sample_id: str) -> Path:
    if sample_id.startswith("leaf-") or sample_id.startswith("disease-"):
        slug = sample_id.split("-", 1)[1]
        for item in plantvillage_manifest():
            if sample_slug(Path(item["file"]).stem) == slug:
                return SAMPLES_DIR / "plantvillage" / item["file"]
    if sample_id.startswith("uav-"):
        slug = sample_id.split("-", 1)[1]
        for path in uav_images():
            if sample_slug(path.stem) == slug:
                return path
    raise FileNotFoundError(sample_id)


def window(rows: tuple[dict[str, str], ...] | list[dict[str, str]], start: int, count: int) -> list[dict[str, str]]:
    if not rows:
        return []
    start = start % len(rows)
    selected = []
    for offset in range(count):
        selected.append(rows[(start + offset) % len(rows)])
    return selected


def save_upload(filename: str, content: bytes, workload_type: str) -> dict[str, Any]:
    ensure_directories()
    upload_id = uuid.uuid4().hex
    suffix = Path(filename).suffix.lower() or ".bin"
    path = UPLOADS_DIR / f"{upload_id}{suffix}"
    path.write_bytes(content)
    record = {
        "upload_id": upload_id,
        "filename": filename,
        "workload_type": workload_type,
        "path": str(path),
        "bytes": len(content),
    }
    (UPLOADS_DIR / f"{upload_id}.json").write_text(json.dumps(record), encoding="utf-8")
    return record


def load_upload(upload_id: str) -> tuple[dict[str, Any], bytes]:
    meta_path = UPLOADS_DIR / f"{upload_id}.json"
    if not meta_path.exists():
        raise FileNotFoundError(upload_id)
    record = json.loads(meta_path.read_text(encoding="utf-8"))
    return record, Path(record["path"]).read_bytes()


def parse_uploaded_csv(content: bytes) -> list[dict[str, str]]:
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(text.splitlines())
    return [{(key or "").strip(): (value or "").strip() for key, value in row.items()} for row in reader]
