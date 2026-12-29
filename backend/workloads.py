"""Smart-agriculture workloads W1–W6 built from real sample records.

The Edge node builds the input once. The same bytes are executed locally or
uploaded to the Cloud worker, so both nodes process identical farm data.
"""

from __future__ import annotations

import csv
import io
import json
import math
import uuid
import zipfile
from typing import Any

import numpy as np
from PIL import Image, ImageFilter

from backend.config import IMAGES_DIR, RUNTIME_DIR, SAMPLES_DIR, WORKLOAD_LABELS, ensure_directories
from backend.datasets import (
    choose_sample,
    image_path_for_sample,
    irrigation_rows,
    load_upload,
    moisture_rows,
    paddy_rows,
    parse_uploaded_csv,
    plantvillage_manifest,
    soil_sample_rows,
    uav_images,
    weather_rows,
    window,
)
from backend.disease_model import predict_image

SIZE_CLASSES = ("small", "medium", "large")
URGENCY_LEVELS = ("low", "medium", "high")
URGENCY_CODE = {"low": 1, "medium": 2, "high": 3}
TYPE_CODE = {"W1": 1, "W2": 2, "W3": 3, "W4": 4, "W5": 5, "W6": 6}

# Demo thresholds applied to real readings. They are operator rules for this
# prototype, not a crop-specific agronomic prescription.
HEAT_ALERT_C = 35.0
HUMIDITY_ALERT_PCT = 90.0
MOISTURE_IRRIGATE_M3M3 = 0.18

# Locked in docs/EXPERIMENT_DESIGN.md before the placement rerun.
DEADLINE_MS = {
    ("W1", "high"): 500,
    ("W1", "medium"): 1500,
    ("W1", "low"): 3000,
    ("W2", "high"): 250,
    ("W2", "medium"): 800,
    ("W2", "low"): 2000,
    ("W3", "high"): 2000,
    ("W3", "medium"): 4000,
    ("W3", "low"): 8000,
    ("W4", "high"): 2000,
    ("W4", "medium"): 4000,
    ("W4", "low"): 8000,
    ("W5", "high"): 3000,
    ("W5", "medium"): 6000,
    ("W5", "low"): 12000,
    ("W6", "high"): 4000,
    ("W6", "medium"): 8000,
    ("W6", "low"): 15000,
}


def default_urgency(workload_type: str) -> str:
    return {
        "W1": "medium",
        "W2": "high",
        "W3": "medium",
        "W4": "medium",
        "W5": "low",
        "W6": "low",
    }[workload_type]


def deadline_for(workload_type: str, urgency: str) -> float:
    return float(DEADLINE_MS.get((workload_type, urgency), 1500))


def batch_count_for(workload_type: str, size_class: str) -> int:
    table = {
        "W3": {"small": 4, "medium": 8, "large": 16},
        "W4": {"small": 2, "medium": 4, "large": 8},
        "W6": {"small": 1, "medium": 4, "large": 12},
    }
    return table[workload_type][size_class]


def reading_count_for(workload_type: str, size_class: str) -> int:
    table = {
        "W1": {"small": 40, "medium": 180, "large": 600},
        "W2": {"small": 30, "medium": 150, "large": 500},
        "W5": {"small": 400, "medium": 2789, "large": 2789},
    }
    return table[workload_type][size_class]


def _jpeg_bytes(image: Image.Image, size: tuple[int, int] | None = None) -> bytes:
    fitted = image.convert("RGB")
    if size is not None:
        fitted.thumbnail(size, Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    fitted.save(buffer, format="JPEG", quality=85)
    return buffer.getvalue()


def pack_images(images: list[tuple[str, bytes]]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in images:
            archive.writestr(name, data)
    return buffer.getvalue()


def unpack_images(payload: bytes) -> list[Image.Image]:
    if payload[:2] == b"PK":
        images = []
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            for name in archive.namelist():
                images.append(Image.open(io.BytesIO(archive.read(name))).convert("RGB"))
        if not images:
            raise ValueError("Image batch is empty")
        return images
    return [_image_from_payload(payload)]


def leaf_batch(seed: int, count: int, sample_id: str | None = None) -> tuple[bytes, dict[str, Any]]:
    manifest = list(plantvillage_manifest())
    if not manifest:
        raise FileNotFoundError("No PlantVillage samples")
    start = 0
    if sample_id and (sample_id.startswith("leaf-") or sample_id.startswith("disease-")):
        chosen = choose_sample("W4" if sample_id.startswith("disease-") else "W3", seed, sample_id)
        start = next(index for index, item in enumerate(manifest) if item["file"] == chosen.get("file"))
    else:
        start = int(seed) % len(manifest)
    packed = []
    labels = []
    for offset in range(count):
        item = manifest[(start + offset) % len(manifest)]
        raw = (SAMPLES_DIR / "plantvillage" / item["file"]).read_bytes()
        packed.append((item["file"], raw))
        labels.append(item.get("model_label") or item.get("class"))
    first = manifest[start]
    sample = {
        "id": sample_id or f"leaf-batch-{start}-{count}",
        "dataset_id": "plantvillage",
        "label": f"{count} PlantVillage leaves starting at {first.get('class') or first['file']}",
        "kind": "image",
        "true_label": labels[0],
        "batch_labels": labels,
    }
    return pack_images(packed), sample


def uav_mosaic(count: int, seed: int) -> Image.Image:
    tiles = uav_images()
    if not tiles:
        raise FileNotFoundError("No UAV tiles")
    chosen = [tiles[(seed + offset) % len(tiles)] for offset in range(count)]
    images = [Image.open(path).convert("RGB") for path in chosen]
    width, height = images[0].size
    columns = 1 if count == 1 else (2 if count <= 4 else 4)
    rows = math.ceil(count / columns)
    mosaic = Image.new("RGB", (columns * width, rows * height))
    for index, image in enumerate(images):
        mosaic.paste(image.resize((width, height)), ((index % columns) * width, (index // columns) * height))
    return mosaic


def mosaic_preview_path(count: int, seed: int = 0) -> str:
    ensure_directories()
    folder = RUNTIME_DIR / "previews"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"uav_mosaic_{count}_{seed}.jpg"
    if not path.exists():
        uav_mosaic(count, seed).save(path, format="JPEG", quality=85)
    return str(path)


def _sample_start(sample_id: str) -> int:
    try:
        return int(sample_id.rsplit("-", 1)[1])
    except (IndexError, ValueError):
        return 0


def _compact_records(records: list[dict[str, str]], keys: tuple[str, ...]) -> list[dict[str, str]]:
    compacted = []
    for row in records:
        compacted.append({key: row.get(key, "") for key in keys if key in row or key in {"measurement_type", "value", "time"}})
    return compacted


def _table_payload(kind: str, sample: dict[str, Any], records: list[dict[str, str]], extra: dict[str, Any] | None = None) -> bytes:
    body = {
        "kind": kind,
        "source": {
            "sample_id": sample.get("id"),
            "dataset_id": sample.get("dataset_id"),
            "label": sample.get("label"),
        },
        "records": records,
    }
    if extra:
        body.update(extra)
    return json.dumps(body, separators=(",", ":")).encode("utf-8")


def _csv_payload(records: list[dict[str, str]]) -> bytes:
    if not records:
        return b""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(records[0].keys()))
    writer.writeheader()
    writer.writerows(records)
    return buffer.getvalue().encode("utf-8")


def _farm_body(payload: bytes) -> dict[str, Any]:
    if payload[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            records = parse_uploaded_csv(archive.read("paddy.csv"))
            soil = parse_uploaded_csv(archive.read("soil.csv")) if "soil.csv" in archive.namelist() else []
        return {
            "kind": "farm-table",
            "records": records,
            "soil_samples": soil,
            "full_table": True,
            "stage_summaries": True,
        }
    text = payload.decode("utf-8-sig")
    if text.lstrip().startswith("{"):
        return json.loads(text)
    records = parse_uploaded_csv(payload)
    return {"kind": "farm-table", "records": records, "soil_samples": [], "full_table": True, "stage_summaries": True}


def build_payload(
    workload_type: str,
    size_class: str,
    seed: int,
    sample_id: str | None = None,
    upload_id: str | None = None,
) -> tuple[bytes, dict[str, Any]]:
    """Create the exact bytes that Edge or Cloud will process."""
    if upload_id:
        upload, raw = load_upload(upload_id)
        if upload["workload_type"] != workload_type:
            raise ValueError("Upload was stored for a different workload")
        sample = {
            "id": f"upload-{upload_id}",
            "dataset_id": "operator-upload",
            "label": upload["filename"],
            "kind": "image" if workload_type in {"W3", "W4", "W6"} else "table",
            "upload_id": upload_id,
        }
        if workload_type in {"W3", "W4", "W6"}:
            image = Image.open(io.BytesIO(raw)).convert("RGB")
            if workload_type in {"W3", "W4"}:
                from backend.leaf_gate import require_leaf_image

                require_leaf_image(image)
            return _jpeg_bytes(image), sample
        records = parse_uploaded_csv(raw)
        if not records:
            raise ValueError("Uploaded CSV has no rows")
        kind = {"W1": "weather", "W2": "moisture", "W5": "farm-table"}[workload_type]
        return _table_payload(kind, sample, records[: reading_count_for(workload_type, size_class) or len(records)]), sample

    sample = choose_sample(workload_type, seed, sample_id)
    count = reading_count_for(workload_type, size_class) if workload_type in {"W1", "W2", "W5"} else 0

    if workload_type == "W1":
        start = _sample_start(sample["id"])
        temperatures = [row for row in weather_rows() if row.get("measurement_type") == "temperature"]
        chosen = window(temperatures, start, count)
        times = {row.get("time") for row in chosen}
        records = [row for row in weather_rows() if row.get("time") in times]
        compact = _compact_records(records, ("time", "measurement_type", "value", "sensor_name"))
        return _table_payload("weather", sample, compact), sample

    if workload_type == "W2":
        start = _sample_start(sample["id"])
        moisture = [
            row
            for row in moisture_rows()
            if row.get("measurement_type") == "water-content" and row.get("depth_cm") == "7.5"
        ]
        records = window(moisture, start, count)
        pump = window(irrigation_rows(), start, min(80, max(10, count // 2)))
        compact = _compact_records(records, ("time", "measurement_type", "value", "depth_cm", "sensor_name"))
        pump_compact = _compact_records(pump, ("time", "measurement_type", "value"))
        return _table_payload("moisture", sample, compact, {"irrigation": pump_compact}), sample

    if workload_type == "W5":
        start = _sample_start(sample["id"])
        rows = list(paddy_rows())
        if size_class == "small":
            records = window(rows, start, min(count, len(rows)))
        else:
            records = rows
        soil = list(soil_sample_rows()) if size_class == "large" else (
            window(soil_sample_rows(), start, min(40, len(soil_sample_rows()) or 1)) if soil_sample_rows() else []
        )
        sample = {**sample, "label": f"Paddy analytics, {len(records)} field rows"}
        if size_class == "small":
            soil_compact = [
                {key: row.get(key, "") for key in ("analyte_name", "analyte_code", "value") if key in row}
                for row in soil
            ]
            keep = ("Variety", "Paddy yield(in Kg)", "30DAI(in mm)", "30DRain( in mm)")
            compact_rows = [{key: row.get(key, "") for key in keep} for row in records]
            return _table_payload(
                "farm-table",
                sample,
                compact_rows,
                {"soil_samples": soil_compact, "full_table": False, "stage_summaries": False},
            ), sample
        # Full-table analytics travel as CSV so the payload stays close to the source file size.
        packed = io.BytesIO()
        with zipfile.ZipFile(packed, "w", compression=zipfile.ZIP_STORED) as archive:
            archive.writestr("paddy.csv", _csv_payload(records))
            archive.writestr("soil.csv", _csv_payload(list(soil) if soil else [{"analyte_name": "", "value": ""}]))
        return packed.getvalue(), sample

    if workload_type in {"W3", "W4"}:
        payload, batch_sample = leaf_batch(seed, batch_count_for(workload_type, size_class), sample_id)
        return payload, {**batch_sample, "true_label": sample.get("true_label") or batch_sample.get("true_label")}

    if workload_type == "W6":
        count = batch_count_for("W6", size_class)
        mosaic = uav_mosaic(count, seed)
        sample = {
            **sample,
            "label": f"UAV mosaic of {count} MaizeMask tile(s)",
            "preview_url": None,
        }
        return _jpeg_bytes(mosaic), sample

    raise ValueError(f"Unknown workload type: {workload_type}")


def persist_sample_image(workload_type: str, size_class: str, seed: int) -> str:
    ensure_directories()
    payload, _sample = build_payload(workload_type, size_class, seed)
    path = IMAGES_DIR / f"{workload_type}_{size_class}_{seed}.jpg"
    if workload_type in {"W3", "W4", "W6"}:
        unpack_images(payload)[0].save(path, format="JPEG", quality=85)
    else:
        path.write_bytes(payload)
    return str(path)


def _image_from_payload(payload: bytes) -> Image.Image:
    return Image.open(io.BytesIO(payload)).convert("RGB")


def _numbers(records: list[dict[str, str]], measurement_type: str) -> list[float]:
    values = []
    for row in records:
        if row.get("measurement_type") != measurement_type:
            continue
        try:
            values.append(float(row["value"]))
        except (KeyError, TypeError, ValueError):
            continue
    return values


def execute_w1(payload: bytes) -> dict[str, Any]:
    body = json.loads(payload.decode("utf-8"))
    records = body["records"]
    temperature = _numbers(records, "temperature")
    humidity = _numbers(records, "rh")
    rain = _numbers(records, "rain")
    if not temperature and records and "temperature" in records[0]:
        temperature = [float(row["temperature"]) for row in records if row.get("temperature")]
    if not temperature:
        raise ValueError("Weather payload has no temperature readings")
    mean_c = float(np.mean(temperature))
    mean_rh = float(np.mean(humidity)) if humidity else None
    alert = bool(mean_c > HEAT_ALERT_C or (mean_rh is not None and mean_rh > HUMIDITY_ALERT_PCT))
    reasons = []
    if mean_c > HEAT_ALERT_C:
        reasons.append(f"mean temperature {mean_c:.1f} C is above {HEAT_ALERT_C:.0f} C")
    if mean_rh is not None and mean_rh > HUMIDITY_ALERT_PCT:
        reasons.append(f"mean humidity {mean_rh:.1f}% is above {HUMIDITY_ALERT_PCT:.0f}%")
    times = [row.get("time") for row in records if row.get("time")]
    return {
        "task": WORKLOAD_LABELS["W1"],
        "source": body.get("source"),
        "samples": len(temperature),
        "window_start": times[0] if times else None,
        "window_end": times[-1] if times else None,
        "mean_c": round(mean_c, 3),
        "min_c": round(float(np.min(temperature)), 3),
        "max_c": round(float(np.max(temperature)), 3),
        "mean_humidity_pct": None if mean_rh is None else round(mean_rh, 3),
        "rain_mm_sum": round(float(np.sum(rain)), 3) if rain else 0.0,
        "alert": alert,
        "alert_reason": "; ".join(reasons) if reasons else "within the demo weather band",
        "threshold_note": "Heat and humidity limits are demo operator rules applied to the real station readings.",
    }


def execute_w2(payload: bytes) -> dict[str, Any]:
    body = json.loads(payload.decode("utf-8"))
    records = body["records"]
    moisture_rows_only = [row for row in records if row.get("measurement_type") in {None, "", "water-content"} or "value" in row]
    values = []
    shallow = []
    for row in moisture_rows_only:
        raw = row.get("value", row.get("moisture"))
        try:
            value = float(raw)
        except (TypeError, ValueError):
            continue
        values.append(value)
        if str(row.get("depth_cm") or "") in {"", "7.5"}:
            shallow.append(value)
    series = shallow or values
    if not series:
        raise ValueError("Moisture payload has no water-content readings")
    mean = float(np.mean(series))
    irrigate = bool(mean < MOISTURE_IRRIGATE_M3M3)
    pump = body.get("irrigation") or []
    flow = _numbers(pump, "flow-rate")
    sensor = next((row.get("sensor_name") for row in records if row.get("sensor_name")), None)
    return {
        "task": WORKLOAD_LABELS["W2"],
        "source": body.get("source"),
        "sensor": sensor,
        "samples": len(series),
        "mean_moisture_m3m3": round(mean, 4),
        "min_moisture_m3m3": round(float(np.min(series)), 4),
        "max_moisture_m3m3": round(float(np.max(series)), 4),
        "irrigate": irrigate,
        "pump_flow_max_gal_per_min": round(float(np.max(flow)), 3) if flow else None,
        "pump_flow_mean_gal_per_min": round(float(np.mean(flow)), 3) if flow else None,
        "alert": irrigate,
        "alert_reason": (
            f"mean shallow moisture {mean:.3f} m3/m3 is below the demo threshold {MOISTURE_IRRIGATE_M3M3}"
            if irrigate
            else "moisture is at or above the demo irrigation threshold"
        ),
        "threshold_note": "The 0.18 m3/m3 limit is a demo rule for this prototype, not a crop-specific prescription.",
    }


def _leaf_metrics(image: Image.Image) -> dict[str, Any]:
    width, height = image.size
    filtered = image.filter(ImageFilter.MedianFilter(size=3))
    arr = np.asarray(filtered).astype(np.float32)
    greenness = float(np.mean(arr[:, :, 1] - 0.5 * (arr[:, :, 0] + arr[:, :, 2])))
    brown = (arr[:, :, 0] > 110) & (arr[:, :, 1] < 120) & (arr[:, :, 2] < 100)
    return {
        "width": width,
        "height": height,
        "greenness_index": round(greenness, 3),
        "brown_pixel_ratio": round(float(np.mean(brown)), 4),
    }


def execute_w3(payload: bytes) -> dict[str, Any]:
    images = unpack_images(payload)
    from backend.leaf_gate import require_leaf_image

    for image in images:
        require_leaf_image(image)
    leaves = [_leaf_metrics(image) for image in images]
    return {
        "task": WORKLOAD_LABELS["W3"],
        "batch_size": len(leaves),
        "width": leaves[0]["width"],
        "height": leaves[0]["height"],
        "greenness_index": round(float(np.mean([item["greenness_index"] for item in leaves])), 3),
        "brown_pixel_ratio": round(float(np.mean([item["brown_pixel_ratio"] for item in leaves])), 4),
        "leaves": leaves,
        "processing": "median filter, greenness index and brown-pixel ratio on each real leaf in the batch",
    }


def execute_w4(payload: bytes) -> dict[str, Any]:
    images = unpack_images(payload)
    from backend.leaf_gate import require_leaf_image

    for image in images:
        require_leaf_image(image)
    predictions = [predict_image(image) for image in images]
    counts: dict[str, int] = {}
    for item in predictions:
        counts[item["prediction"]] = counts.get(item["prediction"], 0) + 1
    top = predictions[0]
    return {
        "task": WORKLOAD_LABELS["W4"],
        **top,
        "batch_size": len(predictions),
        "predictions": [
            {"prediction": item["prediction"], "confidence": item["confidence"]} for item in predictions
        ],
        "class_counts": counts,
        "note": "Predictions from the reused pretrained model. The model card accuracy is not this project's measured accuracy.",
    }


def _float_column(records: list[dict[str, str]], name: str) -> np.ndarray:
    values = []
    for row in records:
        raw = row.get(name)
        if raw in {None, ""}:
            continue
        try:
            values.append(float(raw))
        except ValueError:
            continue
    return np.asarray(values, dtype=float)


def execute_w5(payload: bytes) -> dict[str, Any]:
    body = _farm_body(payload)
    records = body["records"]
    if not records:
        raise ValueError("Farm table is empty")
    if "Paddy yield(in Kg)" in records[0]:
        yields = _float_column(records, "Paddy yield(in Kg)")
        irrigation = _float_column(records, "30DAI(in mm)")
        rain = _float_column(records, "30DRain( in mm)")
        by_variety: dict[str, list[float]] = {}
        for row in records:
            try:
                by_variety.setdefault(row.get("Variety") or "unknown", []).append(float(row["Paddy yield(in Kg)"]))
            except (KeyError, ValueError):
                continue
        variety_means = {
            name: round(float(np.mean(values)), 2) for name, values in sorted(by_variety.items()) if values
        }
        corr = None
        if yields.size and irrigation.size == yields.size and yields.size > 2:
            corr = float(np.corrcoef(irrigation, yields)[0, 1])
        best = max(variety_means, key=variety_means.get) if variety_means else None
        stage_summary = {}
        if body.get("stage_summaries"):
            for column in records[0]:
                if column.endswith("DAI(in mm)") or "Rain" in column or column.endswith("DRain( in mm)"):
                    values = _float_column(records, column)
                    if values.size:
                        stage_summary[column] = round(float(np.mean(values)), 2)
        soil = body.get("soil_samples") or []
        analyte_means: dict[str, list[float]] = {}
        for row in soil:
            name = row.get("analyte_name") or row.get("analyte_code")
            try:
                analyte_means.setdefault(name or "unknown", []).append(float(row["value"]))
            except (KeyError, TypeError, ValueError):
                continue
        soil_summary = {
            name: round(float(np.mean(values)), 3)
            for name, values in sorted(analyte_means.items())
            if values
        }
        return {
            "task": WORKLOAD_LABELS["W5"],
            "source": body.get("source"),
            "rows": len(records),
            "mean_yield_kg": round(float(np.mean(yields)), 2) if yields.size else None,
            "min_yield_kg": round(float(np.min(yields)), 2) if yields.size else None,
            "max_yield_kg": round(float(np.max(yields)), 2) if yields.size else None,
            "mean_early_irrigation_mm": round(float(np.mean(irrigation)), 2) if irrigation.size else None,
            "mean_early_rain_mm": round(float(np.mean(rain)), 2) if rain.size else None,
            "irrigation_yield_corr": None if corr is None or math.isnan(corr) else round(corr, 4),
            "yield_by_variety_kg": variety_means,
            "highest_mean_yield_variety": best,
            "soil_sample_rows": len(soil),
            "soil_analyte_means": dict(list(soil_summary.items())[:6]),
            "full_table": bool(body.get("full_table")),
            "stage_means": stage_summary,
            "recommendation": (
                f"In this sample, {best} has the highest mean yield. Compare irrigation and rainfall before changing a schedule."
                if best
                else "Not enough yield rows to summarise."
            ),
        }

    numeric_columns = []
    for key in records[0]:
        column = _float_column(records, key)
        if column.size:
            numeric_columns.append(key)
    summary = {
        key: round(float(np.mean(_float_column(records, key))), 4) for key in numeric_columns[:8]
    }
    return {
        "task": WORKLOAD_LABELS["W5"],
        "source": body.get("source"),
        "rows": len(records),
        "numeric_means": summary,
        "recommendation": "Uploaded table summarised. Use a CSV with the shipped column names for the paddy yield report.",
    }


def execute_w6(payload: bytes) -> dict[str, Any]:
    images = unpack_images(payload)
    image = images[0]
    image = image.filter(ImageFilter.MedianFilter(size=3))
    arr = np.asarray(image).astype(np.float32)
    width, height = image.size
    tile = 64
    tiles_x = math.ceil(width / tile)
    tiles_y = math.ceil(height / tile)
    veg_scores = []
    tile_spread = []
    for ty in range(tiles_y):
        for tx in range(tiles_x):
            patch = arr[ty * tile : (ty + 1) * tile, tx * tile : (tx + 1) * tile]
            if patch.size == 0:
                continue
            index = patch[:, :, 1] - patch[:, :, 0]
            veg_scores.append(float(np.mean(index)))
            tile_spread.append(float(np.std(index)))
    vegetation_pixels = float(np.mean(arr[:, :, 1] > arr[:, :, 0]))
    return {
        "task": WORKLOAD_LABELS["W6"],
        "width": width,
        "height": height,
        "tiles": len(veg_scores),
        "vegetation_coverage": round(vegetation_pixels, 4),
        "mean_tile_index": round(float(np.mean(veg_scores) if veg_scores else 0.0), 3),
        "mean_tile_spread": round(float(np.mean(tile_spread) if tile_spread else 0.0), 3),
        "processing": "tile vegetation index on the real UAV tile or mosaic",
        "note": "This is vegetation analysis of MaizeMask pixels. Medium and large jobs stitch the published 640×640 tiles into a mosaic because full survey frames were not released. It is not a trained weed detector.",
    }


EXECUTORS = {
    "W1": execute_w1,
    "W2": execute_w2,
    "W3": execute_w3,
    "W4": execute_w4,
    "W5": execute_w5,
    "W6": execute_w6,
}


def execute_payload(workload_type: str, payload: bytes, passes: int = 1) -> dict[str, Any]:
    if workload_type not in EXECUTORS:
        raise ValueError(f"Unknown workload type: {workload_type}")
    result: dict[str, Any] = {}
    for _ in range(max(1, passes)):
        result = EXECUTORS[workload_type](payload)
    result["compute_passes"] = max(1, passes)
    return result


def execute_workload(workload_type: str, seed: int, size_class: str) -> dict[str, Any]:
    """Convenience helper for tests: build the payload, then execute it."""
    if size_class not in SIZE_CLASSES:
        raise ValueError(f"Unknown size class: {size_class}")
    payload, _sample = build_payload(workload_type, size_class, seed)
    return execute_payload(workload_type, payload)


def build_workload_spec(
    workload_type: str,
    size_class: str = "medium",
    urgency: str | None = None,
    seed: int | None = None,
    workload_id: str | None = None,
    sample_id: str | None = None,
    upload_id: str | None = None,
) -> dict[str, Any]:
    if workload_type not in TYPE_CODE:
        raise ValueError(f"Unknown workload type: {workload_type}")
    if size_class not in SIZE_CLASSES:
        raise ValueError(f"Unknown size class: {size_class}")
    urgency = urgency or default_urgency(workload_type)
    if urgency not in URGENCY_LEVELS:
        raise ValueError(f"Unknown urgency: {urgency}")
    seed = int(seed if seed is not None else np.random.randint(1, 10_000_000))
    payload, sample = build_payload(workload_type, size_class, seed, sample_id=sample_id, upload_id=upload_id)
    size_kb = round(len(payload) / 1024.0, 3)
    preview_url = None
    if sample.get("kind") == "image" and not upload_id:
        if workload_type == "W6":
            preview_url = f"/api/samples/uav-mosaic-{batch_count_for('W6', size_class)}-{seed}/preview"
        else:
            manifest = list(plantvillage_manifest())
            first = manifest[int(seed) % len(manifest)] if not sample_id else None
            if sample_id and (sample_id.startswith("leaf-") or sample_id.startswith("disease-")):
                preview_url = f"/api/samples/{sample_id}/preview"
            elif first:
                from backend.datasets import sample_slug
                from pathlib import Path as _Path

                slug = sample_slug(_Path(first["file"]).stem)
                prefix = "disease" if workload_type == "W4" else "leaf"
                preview_url = f"/api/samples/{prefix}-{slug}/preview"
    elif upload_id and workload_type in {"W3", "W4", "W6"}:
        preview_url = f"/api/uploads/{upload_id}/preview"
    return {
        "id": workload_id or str(uuid.uuid4()),
        "workload_type": workload_type,
        "label": WORKLOAD_LABELS[workload_type],
        "size_class": size_class,
        "size_kb": size_kb,
        "urgency": urgency,
        "urgency_code": URGENCY_CODE[urgency],
        "deadline_ms": deadline_for(workload_type, urgency),
        "payload_seed": seed,
        "sample_id": sample.get("id"),
        "upload_id": upload_id,
        "source_label": sample.get("label"),
        "dataset_id": sample.get("dataset_id"),
        "true_label": sample.get("true_label"),
        "preview_url": preview_url,
        "type_code": TYPE_CODE[workload_type],
        "transfer_bytes": len(payload),
        "payload": payload,
    }


def public_spec(spec: dict[str, Any]) -> dict[str, Any]:
    """Drop raw payload bytes before returning a workload to the dashboard."""
    return {key: value for key, value in spec.items() if key != "payload"}


# Kept so older helper scripts that imported the CSV reader name still fail clearly
# if they expected synthetic generators. Real rows are loaded through backend.datasets.
def read_sample_csv(path: str) -> list[dict[str, str]]:
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))
