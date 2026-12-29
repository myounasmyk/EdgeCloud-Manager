"""Per-user farm, field, reading, check and alert storage."""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timedelta, timezone
from typing import Any

from backend.db import get_conn, utc_now
from backend.passwords import hash_token
from backend.units import public_reading, validate_reading

WATER_ALERT_CODES = ("moisture_low", "water_yes")
WEATHER_ALERT_CODES = ("temp_high", "humidity_high", "weather_alert")
LEAF_ALERT_CODES = ("disease_problem_suggestion",)
ACTIONABLE_ALERT_CODES = WATER_ALERT_CODES + WEATHER_ALERT_CODES + LEAF_ALERT_CODES
ALERT_KIND = {
    "moisture_low": "water",
    "water_yes": "water",
    "temp_high": "weather",
    "humidity_high": "weather",
    "weather_alert": "weather",
    "disease_problem_suggestion": "leaf",
}
KIND_CODES = {
    "water": WATER_ALERT_CODES,
    "weather": WEATHER_ALERT_CODES,
    "leaf": LEAF_ALERT_CODES,
}
LEAF_CROP_FAMILIES = {
    "tomato": "Tomato",
    "tomatoes": "Tomato",
    "tamatar": "Tomato",
    "ٹماٹر": "Tomato",
    "potato": "Potato",
    "potatoes": "Potato",
    "aloo": "Potato",
    "آلو": "Potato",
    "pepper": "Pepper",
    "peppers": "Pepper",
    "bell pepper": "Pepper",
    "chilli": "Pepper",
    "chili": "Pepper",
    "capsicum": "Pepper",
    "mirch": "Pepper",
    "مرچ": "Pepper",
}
LEAF_UNAVAILABLE = "The leaf check is only available for pepper, potato and tomato."


def leaf_crop_family(crop: str | None) -> str | None:
    text = (crop or "").strip().lower()
    if not text:
        return None
    if text in LEAF_CROP_FAMILIES:
        return LEAF_CROP_FAMILIES[text]
    for name, family in LEAF_CROP_FAMILIES.items():
        if name in text:
            return family
    return None


def _demo_reading_times() -> tuple[str, str]:
    now = datetime.now(timezone.utc).replace(microsecond=0)
    earlier = (now - timedelta(days=1)).replace(hour=8, minute=0, second=0)
    later = now.replace(hour=8, minute=0, second=0)
    if later >= now:
        later = now - timedelta(hours=1)
    return earlier.isoformat(), later.isoformat()

DEFAULT_THRESHOLDS = {
    "moisture_min": 0.18,
    "temp_max": 35.0,
    "humidity_max": 90.0,
    "rain_watch_mm": None,
}


def _row(row: Any) -> dict[str, Any]:
    return dict(row) if row else {}


def refresh_demo_reading_dates(user_id: int) -> None:
    earlier, later = _demo_reading_times()
    with get_conn() as conn:
        farm = conn.execute("SELECT id, is_sample FROM farms WHERE user_id=?", (user_id,)).fetchone()
        if not farm or not farm["is_sample"]:
            return
        fields = conn.execute("SELECT id FROM fields WHERE farm_id=? ORDER BY id", (farm["id"],)).fetchall()
        for field in fields:
            rows = conn.execute(
                """
                SELECT id FROM readings
                WHERE user_id=? AND field_id=? AND is_sample=1
                ORDER BY id
                """,
                (user_id, field["id"]),
            ).fetchall()
            stamps = [earlier, later]
            for index, row in enumerate(rows):
                conn.execute(
                    "UPDATE readings SET ts=? WHERE id=?",
                    (stamps[min(index, len(stamps) - 1)], row["id"]),
                )


def ensure_demo_farm(user_id: int) -> None:
    with get_conn() as conn:
        existing = conn.execute("SELECT id FROM farms WHERE user_id=?", (user_id,)).fetchone()
        if existing:
            refresh_needed = True
        else:
            refresh_needed = False
            cursor = conn.execute(
                "INSERT INTO farms(user_id, name, location, is_sample, created_at) VALUES (?, ?, ?, 1, ?)",
                (user_id, "Demo farm", "Sample location, not a real farm", utc_now()),
            )
            farm_id = int(cursor.lastrowid)
            fields = [("North plot", "wheat"), ("South plot", "tomato")]
            field_ids = []
            for name, crop in fields:
                field_cursor = conn.execute(
                    "INSERT INTO fields(farm_id, name, crop, area_note, created_at) VALUES (?, ?, ?, ?, ?)",
                    (farm_id, name, crop, "Sample field", utc_now()),
                )
                field_id = int(field_cursor.lastrowid)
                field_ids.append(field_id)
                conn.execute(
                    "INSERT INTO field_thresholds(field_id, moisture_min, temp_max, humidity_max) VALUES (?, 0.18, 35, 90)",
                    (field_id,),
                )
            earlier, later = _demo_reading_times()
            sample_rows = [
                (field_ids[0], earlier, 0.16, 29.4, 58.0, 0.0),
                (field_ids[0], later, 0.15, 30.1, 60.0, 0.0),
                (field_ids[1], earlier, 0.22, 28.2, 64.0, 1.2),
                (field_ids[1], later, 0.21, 27.8, 66.0, 0.4),
            ]
            for field_id, ts, moisture, temperature, humidity, rainfall in sample_rows:
                conn.execute(
                    """
                    INSERT INTO readings(user_id, field_id, ts, moisture, temperature, humidity, rainfall, source, is_sample)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'sample', 1)
                    """,
                    (user_id, field_id, ts, moisture, temperature, humidity, rainfall),
                )
    if refresh_needed:
        refresh_demo_reading_dates(user_id)


def get_farm_for_user(user_id: int) -> dict[str, Any] | None:
    with get_conn() as conn:
        farm = conn.execute("SELECT * FROM farms WHERE user_id=? ORDER BY id LIMIT 1", (user_id,)).fetchone()
        if not farm:
            return None
        fields = conn.execute("SELECT * FROM fields WHERE farm_id=? ORDER BY id", (farm["id"],)).fetchall()
    return {**dict(farm), "fields": [dict(item) for item in fields]}


def save_farm(user_id: int, name: str, location: str) -> dict[str, Any]:
    name = name.strip()
    if not name:
        raise ValueError("Enter a farm name.")
    current = get_farm_for_user(user_id)
    with get_conn() as conn:
        if current:
            conn.execute(
                "UPDATE farms SET name=?, location=?, is_sample=0 WHERE id=? AND user_id=?",
                (name, location.strip(), current["id"], user_id),
            )
        else:
            conn.execute(
                "INSERT INTO farms(user_id, name, location, is_sample, created_at) VALUES (?, ?, ?, 0, ?)",
                (user_id, name, location.strip(), utc_now()),
            )
    farm = get_farm_for_user(user_id)
    assert farm is not None
    return farm


def get_field(user_id: int, field_id: int) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT fields.*, farms.user_id, farms.is_sample AS farm_is_sample
            FROM fields JOIN farms ON farms.id = fields.farm_id
            WHERE fields.id=? AND farms.user_id=?
            """,
            (field_id, user_id),
        ).fetchone()
    return dict(row) if row else None


def add_field(user_id: int, name: str, crop: str, area_note: str = "") -> dict[str, Any]:
    farm = get_farm_for_user(user_id)
    if not farm:
        raise ValueError("Add your farm first.")
    name = name.strip()
    if not name:
        raise ValueError("Enter a field name.")
    with get_conn() as conn:
        cursor = conn.execute(
            "INSERT INTO fields(farm_id, name, crop, area_note, created_at) VALUES (?, ?, ?, ?, ?)",
            (farm["id"], name, crop.strip(), area_note.strip(), utc_now()),
        )
        field_id = int(cursor.lastrowid)
        conn.execute(
            "INSERT INTO field_thresholds(field_id, moisture_min, temp_max, humidity_max) VALUES (?, 0.18, 35, 90)",
            (field_id,),
        )
        conn.execute("UPDATE farms SET is_sample=0 WHERE id=?", (farm["id"],))
    field = get_field(user_id, field_id)
    assert field is not None
    return field


def update_field(user_id: int, field_id: int, name: str, crop: str, area_note: str = "") -> dict[str, Any]:
    if not get_field(user_id, field_id):
        raise ValueError("Field not found.")
    if not name.strip():
        raise ValueError("Enter a field name.")
    with get_conn() as conn:
        conn.execute(
            "UPDATE fields SET name=?, crop=?, area_note=? WHERE id=?",
            (name.strip(), crop.strip(), area_note.strip(), field_id),
        )
    field = get_field(user_id, field_id)
    assert field is not None
    return field


def delete_field(user_id: int, field_id: int) -> None:
    if not get_field(user_id, field_id):
        raise ValueError("Field not found.")
    with get_conn() as conn:
        conn.execute("DELETE FROM readings WHERE field_id=? AND user_id=?", (field_id, user_id))
        conn.execute("DELETE FROM field_thresholds WHERE field_id=?", (field_id,))
        conn.execute("DELETE FROM devices WHERE field_id=? AND user_id=?", (field_id, user_id))
        conn.execute("DELETE FROM farm_alerts WHERE field_id=? AND user_id=?", (field_id, user_id))
        conn.execute("DELETE FROM fields WHERE id=?", (field_id,))


def get_thresholds(user_id: int, field_id: int) -> dict[str, Any]:
    if not get_field(user_id, field_id):
        raise ValueError("Field not found.")
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM field_thresholds WHERE field_id=?", (field_id,)).fetchone()
    if not row:
        return {"field_id": field_id, **DEFAULT_THRESHOLDS}
    return dict(row)


def save_thresholds(user_id: int, field_id: int, values: dict[str, Any]) -> dict[str, Any]:
    current = get_thresholds(user_id, field_id)
    merged = {
        "moisture_min": float(values.get("moisture_min", current["moisture_min"])),
        "temp_max": float(values.get("temp_max", current["temp_max"])),
        "humidity_max": float(values.get("humidity_max", current["humidity_max"])),
        "rain_watch_mm": values.get("rain_watch_mm", current.get("rain_watch_mm")),
    }
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO field_thresholds(field_id, moisture_min, temp_max, humidity_max, rain_watch_mm)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(field_id) DO UPDATE SET
                moisture_min=excluded.moisture_min,
                temp_max=excluded.temp_max,
                humidity_max=excluded.humidity_max,
                rain_watch_mm=excluded.rain_watch_mm
            """,
            (field_id, merged["moisture_min"], merged["temp_max"], merged["humidity_max"], merged["rain_watch_mm"]),
        )
    return get_thresholds(user_id, field_id)


def add_reading(
    user_id: int,
    field_id: int,
    *,
    moisture: float | None = None,
    temperature: float | None = None,
    humidity: float | None = None,
    rainfall: float | None = None,
    ts: str | None = None,
    source: str = "typed",
    is_sample: bool = False,
) -> dict[str, Any]:
    if not get_field(user_id, field_id):
        raise ValueError("Field not found.")
    cleaned = validate_reading(
        moisture=moisture,
        temperature=temperature,
        humidity=humidity,
        rainfall=rainfall,
    )
    moisture = cleaned["moisture"]
    temperature = cleaned["temperature"]
    humidity = cleaned["humidity"]
    rainfall = cleaned["rainfall"]
    if all(value is None for value in (moisture, temperature, humidity, rainfall)):
        raise ValueError("Enter at least one reading.")
    with get_conn() as conn:
        cursor = conn.execute(
            """
            INSERT INTO readings(user_id, field_id, ts, moisture, temperature, humidity, rainfall, source, is_sample)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, field_id, ts or utc_now(), moisture, temperature, humidity, rainfall, source, int(is_sample)),
        )
        reading_id = int(cursor.lastrowid)
        row = conn.execute("SELECT * FROM readings WHERE id=?", (reading_id,)).fetchone()
    reading = public_reading(dict(row))
    evaluate_reading_alerts(user_id, reading)
    return reading


def list_readings(user_id: int, field_id: int, limit: int = 60) -> list[dict[str, Any]]:
    if not get_field(user_id, field_id):
        raise ValueError("Field not found.")
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM readings WHERE user_id=? AND field_id=? ORDER BY ts DESC, id DESC LIMIT ?",
            (user_id, field_id, limit),
        ).fetchall()
    return [public_reading(dict(row)) for row in rows]


def latest_reading(user_id: int, field_id: int) -> dict[str, Any] | None:
    rows = list_readings(user_id, field_id, 1)
    return rows[0] if rows else None


def readings_as_csv(user_id: int, field_id: int, kind: str, latest_only: bool = False) -> bytes:
    rows = list(reversed(list_readings(user_id, field_id, 1 if latest_only else 200)))
    if not rows:
        raise ValueError("Add a reading for this field first.")
    buffer = io.StringIO()
    if kind == "W1":
        writer = csv.DictWriter(buffer, fieldnames=["time", "measurement_type", "value"])
        writer.writeheader()
        for row in rows:
            if row["temperature"] is not None:
                writer.writerow({"time": row["ts"], "measurement_type": "temperature", "value": row["temperature"]})
            if row["humidity"] is not None:
                writer.writerow({"time": row["ts"], "measurement_type": "rh", "value": row["humidity"]})
            if row["rainfall"] is not None:
                writer.writerow({"time": row["ts"], "measurement_type": "rain", "value": row["rainfall"]})
    elif kind == "W2":
        writer = csv.DictWriter(buffer, fieldnames=["time", "measurement_type", "depth_cm", "value"])
        writer.writeheader()
        wrote = False
        for row in rows:
            if row["moisture"] is None:
                continue
            writer.writerow(
                {
                    "time": row["ts"],
                    "measurement_type": "water-content",
                    "depth_cm": "7.5",
                    "value": row["moisture"],
                }
            )
            wrote = True
        if not wrote:
            raise ValueError("Add a soil moisture reading for this field first.")
    else:
        writer = csv.DictWriter(buffer, fieldnames=["time", "moisture", "temperature", "humidity", "rainfall"])
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "time": row["ts"],
                    "moisture": row["moisture"] if row["moisture"] is not None else "",
                    "temperature": row["temperature"] if row["temperature"] is not None else "",
                    "humidity": row["humidity"] if row["humidity"] is not None else "",
                    "rainfall": row["rainfall"] if row["rainfall"] is not None else "",
                }
            )
    return buffer.getvalue().encode("utf-8")


def resolve_alerts(user_id: int, field_id: int | None, codes: tuple[str, ...] | list[str]) -> None:
    if not codes:
        return
    placeholders = ",".join("?" for _ in codes)
    with get_conn() as conn:
        conn.execute(
            f"""
            UPDATE farm_alerts SET handled=1
            WHERE user_id=? AND field_id IS ? AND handled=0 AND code IN ({placeholders})
            """,
            (user_id, field_id, *codes),
        )


def resolve_kind(user_id: int, field_id: int | None, kind: str) -> None:
    resolve_alerts(user_id, field_id, KIND_CODES.get(kind, ()))


def add_alert(user_id: int, field_id: int | None, level: str, code: str, message: str, check_id: int | None = None) -> None:
    if code not in ACTIONABLE_ALERT_CODES:
        return
    kind = ALERT_KIND[code]
    with get_conn() as conn:
        existing = conn.execute(
            f"""
            SELECT id FROM farm_alerts
            WHERE user_id=? AND field_id IS ? AND handled=0 AND code IN ({",".join("?" for _ in KIND_CODES[kind])})
            ORDER BY id DESC
            """,
            (user_id, field_id, *KIND_CODES[kind]),
        ).fetchall()
        if existing:
            keep_id = int(existing[0]["id"])
            conn.execute(
                "UPDATE farm_alerts SET ts=?, level=?, code=?, message=?, check_id=? WHERE id=?",
                (utc_now(), level, code, message, check_id, keep_id),
            )
            extra_ids = [int(row["id"]) for row in existing[1:]]
            if extra_ids:
                conn.execute(
                    f"UPDATE farm_alerts SET handled=1 WHERE id IN ({','.join('?' for _ in extra_ids)})",
                    extra_ids,
                )
            return
        conn.execute(
            """
            INSERT INTO farm_alerts(user_id, field_id, ts, level, code, message, handled, check_id)
            VALUES (?, ?, ?, ?, ?, ?, 0, ?)
            """,
            (user_id, field_id, utc_now(), level, code, message, check_id),
        )


def evaluate_reading_alerts(user_id: int, reading: dict[str, Any]) -> None:
    field_id = int(reading["field_id"])
    thresholds = get_thresholds(user_id, field_id)
    field = get_field(user_id, field_id)
    field_name = field["name"] if field else "Field"
    if reading.get("moisture") is not None and float(reading["moisture"]) >= float(thresholds["moisture_min"]):
        resolve_kind(user_id, field_id, "water")
    if reading.get("moisture") is not None and float(reading["moisture"]) < float(thresholds["moisture_min"]):
        add_alert(
            user_id,
            field_id,
            "act",
            "moisture_low",
            f"{field_name}: The soil is drier than the limit set for this field.",
        )
    temp_ok = reading.get("temperature") is None or float(reading["temperature"]) <= float(thresholds["temp_max"])
    humidity_ok = reading.get("humidity") is None or float(reading["humidity"]) <= float(thresholds["humidity_max"])
    if reading.get("temperature") is not None and temp_ok:
        resolve_alerts(user_id, field_id, ("temp_high",))
    if reading.get("humidity") is not None and humidity_ok:
        resolve_alerts(user_id, field_id, ("humidity_high",))
    if temp_ok and humidity_ok and (reading.get("temperature") is not None or reading.get("humidity") is not None):
        resolve_alerts(user_id, field_id, ("weather_alert",))
    if reading.get("temperature") is not None and not temp_ok:
        add_alert(
            user_id,
            field_id,
            "watch",
            "temp_high",
            f"{field_name}: The temperature is higher than the limit set for this field.",
        )
    if reading.get("humidity") is not None and not humidity_ok:
        add_alert(
            user_id,
            field_id,
            "watch",
            "humidity_high",
            f"{field_name}: The humidity is higher than the limit set for this field.",
        )


def apply_check_alerts(user_id: int, field: dict[str, Any], advice: dict[str, Any], check_id: int | None = None) -> None:
    field_id = int(field["id"])
    field_name = field["name"]
    code = advice.get("code")
    if code in {"water_no"}:
        resolve_kind(user_id, field_id, "water")
        return
    if code in {"weather_ok"}:
        resolve_kind(user_id, field_id, "weather")
        return
    if code in {"disease_healthy_suggestion", "leaf_unavailable"}:
        resolve_kind(user_id, field_id, "leaf")
        return
    if code == "water_yes":
        add_alert(user_id, field_id, "act", "water_yes", f"{field_name}: The soil looks dry. This field may need water.", check_id)
        return
    if code == "weather_alert":
        add_alert(
            user_id,
            field_id,
            advice.get("level") or "watch",
            "weather_alert",
            f"{field_name}: The weather reading is hotter or more humid than the limit set for this field.",
            check_id,
        )
        return
    if code == "disease_problem_suggestion" and leaf_crop_family(field.get("crop")):
        add_alert(
            user_id,
            field_id,
            "watch",
            "disease_problem_suggestion",
            f"{field_name}: The photo check suggests a possible leaf problem. This is not a diagnosis.",
            check_id,
        )


def reconcile_alerts(user_id: int) -> None:
    farm = get_farm_for_user(user_id)
    with get_conn() as conn:
        conn.execute(
            f"""
            UPDATE farm_alerts SET handled=1
            WHERE user_id=? AND handled=0 AND code NOT IN ({",".join("?" for _ in ACTIONABLE_ALERT_CODES)})
            """,
            (user_id, *ACTIONABLE_ALERT_CODES),
        )
    if not farm:
        return
    for field in farm["fields"]:
        field_id = int(field["id"])
        if not leaf_crop_family(field.get("crop")):
            resolve_kind(user_id, field_id, "leaf")
        latest = latest_reading(user_id, field_id)
        if latest:
            evaluate_reading_alerts(user_id, latest)
        checks = list_checks(user_id, field_id, 20)
        seen_questions: set[str] = set()
        for check in checks:
            question = check.get("question") or ""
            if question in seen_questions:
                continue
            seen_questions.add(question)
            try:
                advice = json.loads(check.get("advice_json") or "{}")
            except ValueError:
                advice = {}
            if latest and question in {"water", "weather"} and str(check.get("ts") or "") < str(latest.get("ts") or ""):
                continue
            apply_check_alerts(user_id, field, advice, check.get("id"))


def list_alerts(user_id: int, include_handled: bool = False) -> list[dict[str, Any]]:
    query = "SELECT * FROM farm_alerts WHERE user_id=?"
    if not include_handled:
        query += " AND handled=0"
    query += " ORDER BY ts DESC, id DESC"
    with get_conn() as conn:
        rows = conn.execute(query, (user_id,)).fetchall()
    return [dict(row) for row in rows]


def mark_alert_handled(user_id: int, alert_id: int) -> dict[str, Any]:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM farm_alerts WHERE id=? AND user_id=?", (alert_id, user_id)).fetchone()
        if not row:
            raise ValueError("Alert not found.")
        conn.execute("UPDATE farm_alerts SET handled=1 WHERE id=?", (alert_id,))
        updated = conn.execute("SELECT * FROM farm_alerts WHERE id=?", (alert_id,)).fetchone()
    return dict(updated)


def save_check(payload: dict[str, Any]) -> dict[str, Any]:
    with get_conn() as conn:
        cursor = conn.execute(
            """
            INSERT INTO farm_checks(
                user_id, field_id, ts, question, workload_type, sample_data, ran_on,
                completion_ms, advice_json, result_json, decision_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["user_id"],
                payload.get("field_id"),
                utc_now(),
                payload["question"],
                payload["workload_type"],
                int(payload.get("sample_data") or 0),
                payload.get("ran_on"),
                payload.get("completion_ms"),
                payload.get("advice_json"),
                payload.get("result_json"),
                payload.get("decision_id"),
            ),
        )
        check_id = int(cursor.lastrowid)
        row = conn.execute("SELECT * FROM farm_checks WHERE id=?", (check_id,)).fetchone()
    return dict(row)


def list_checks(user_id: int, field_id: int | None = None, limit: int = 40) -> list[dict[str, Any]]:
    with get_conn() as conn:
        if field_id is None:
            rows = conn.execute(
                "SELECT * FROM farm_checks WHERE user_id=? ORDER BY id DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM farm_checks WHERE user_id=? AND field_id=? ORDER BY id DESC LIMIT ?",
                (user_id, field_id, limit),
            ).fetchall()
    return [dict(row) for row in rows]


def create_device(user_id: int, field_id: int, name: str, token_hash: str) -> dict[str, Any]:
    if not get_field(user_id, field_id):
        raise ValueError("Field not found.")
    with get_conn() as conn:
        cursor = conn.execute(
            "INSERT INTO devices(user_id, field_id, name, token_hash, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, field_id, name.strip() or "Sensor", token_hash, utc_now()),
        )
        device_id = int(cursor.lastrowid)
        row = conn.execute("SELECT id, user_id, field_id, name, created_at FROM devices WHERE id=?", (device_id,)).fetchone()
    return dict(row)


def list_devices(user_id: int) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, user_id, field_id, name, created_at FROM devices WHERE user_id=? ORDER BY id",
            (user_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def device_from_token(token: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM devices WHERE token_hash=?", (hash_token(token),)).fetchone()
    return dict(row) if row else None


def home_overview(user_id: int) -> dict[str, Any]:
    farm = get_farm_for_user(user_id)
    if farm and farm.get("is_sample"):
        refresh_demo_reading_dates(user_id)
        farm = get_farm_for_user(user_id)
    reconcile_alerts(user_id)
    alerts = list_alerts(user_id)
    fields = []
    if farm:
        for field in farm["fields"]:
            latest = latest_reading(user_id, int(field["id"]))
            fields.append({**field, "latest": latest, "thresholds": get_thresholds(user_id, int(field["id"]))})
    return {
        "farm": farm,
        "fields": fields,
        "alerts": alerts,
        "needs_setup": farm is None or not farm["fields"],
        "sample_data": bool(farm and farm.get("is_sample")),
    }
