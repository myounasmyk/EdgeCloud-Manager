"""CSV import helpers for farmer readings.

Accepts common column names and returns friendly validation errors.
"""

from __future__ import annotations

import csv
import io
from typing import Any

COLUMN_ALIASES = {
    "time": {"time", "timestamp", "datetime", "date", "recorded_at"},
    "field": {"field", "field_name", "plot", "plot_name"},
    "moisture": {"moisture", "soil_moisture", "soil moisture", "water-content", "water_content", "m3m3", "vwc"},
    "temperature": {"temperature", "temp", "temp_c", "air_temperature", "temperature_c"},
    "humidity": {"humidity", "rh", "relative_humidity", "humidity_pct"},
    "rainfall": {"rainfall", "rain", "rain_mm", "precipitation"},
}

TEMPLATE_CSV = "time,field,moisture,temperature,humidity,rainfall\n2026-04-01T08:00:00,North plot,0.16,29.5,61,0\n"


def _normalise(name: str) -> str:
    return " ".join((name or "").strip().lower().replace("_", " ").replace("-", " ").split())


def map_headers(headers: list[str]) -> dict[str, str]:
    mapped: dict[str, str] = {}
    normalised = {_normalise(header): header for header in headers}
    for canonical, aliases in COLUMN_ALIASES.items():
        alias_norm = {_normalise(alias) for alias in aliases}
        for key, original in normalised.items():
            if key in alias_norm:
                mapped[canonical] = original
                break
    return mapped


def _to_float(value: str | None) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError as exc:
        raise ValueError(f"'{text}' is not a number") from exc


def parse_readings_csv(content: bytes) -> dict[str, Any]:
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Save the file as a UTF-8 CSV and try again.") from exc
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("The CSV has no header row. Download the template and use those column names.")
    mapped = map_headers(list(reader.fieldnames))
    if not any(key in mapped for key in ("moisture", "temperature", "humidity", "rainfall")):
        raise ValueError(
            "No reading columns were found. Use moisture, temperature, humidity or rainfall. "
            "Common names such as temp, rh and rain also work."
        )
    rows = []
    errors = []
    for index, raw in enumerate(reader, start=2):
        try:
            item = {
                "time": (raw.get(mapped["time"]) or "").strip() if "time" in mapped else "",
                "field": (raw.get(mapped["field"]) or "").strip() if "field" in mapped else "",
                "moisture": _to_float(raw.get(mapped["moisture"])) if "moisture" in mapped else None,
                "temperature": _to_float(raw.get(mapped["temperature"])) if "temperature" in mapped else None,
                "humidity": _to_float(raw.get(mapped["humidity"])) if "humidity" in mapped else None,
                "rainfall": _to_float(raw.get(mapped["rainfall"])) if "rainfall" in mapped else None,
            }
        except ValueError as exc:
            errors.append(f"Row {index}: {exc}")
            continue
        if all(item[key] is None for key in ("moisture", "temperature", "humidity", "rainfall")):
            errors.append(f"Row {index}: no reading values were found.")
            continue
        rows.append(item)
    if not rows:
        detail = " ".join(errors[:4]) if errors else "The CSV has no usable rows."
        raise ValueError(detail)
    return {"rows": rows, "errors": errors, "columns": mapped}
