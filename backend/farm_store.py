"""Per-user farm, field, reading, check and alert storage."""

from __future__ import annotations

import csv
import io
from typing import Any

from backend.db import get_conn, utc_now
from backend.passwords import hash_token
from backend.units import public_reading, validate_reading

DEFAULT_THRESHOLDS = {
    "moisture_min": 0.18,
    "temp_max": 35.0,
    "humidity_max": 90.0,
    "rain_watch_mm": None,
}


def _row(row: Any) -> dict[str, Any]:
    return dict(row) if row else {}


def ensure_demo_farm(user_id: int) -> None:
    with get_conn() as conn:
        existing = conn.execute("SELECT id FROM farms WHERE user_id=?", (user_id,)).fetchone()
        if existing:
            return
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
        sample_rows = [
            (field_ids[0], "2026-04-01T08:00:00+00:00", 0.16, 29.4, 58.0, 0.0),
            (field_ids[0], "2026-04-02T08:00:00+00:00", 0.15, 30.1, 60.0, 0.0),
            (field_ids[1], "2026-04-01T08:00:00+00:00", 0.22, 28.2, 64.0, 1.2),
            (field_ids[1], "2026-04-02T08:00:00+00:00", 0.21, 27.8, 66.0, 0.4),
        ]
        for field_id, ts, moisture, temperature, humidity, rainfall in sample_rows:
            conn.execute(
                """
                INSERT INTO readings(user_id, field_id, ts, moisture, temperature, humidity, rainfall, source, is_sample)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'sample', 1)
                """,
                (user_id, field_id, ts, moisture, temperature, humidity, rainfall),
            )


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


def add_alert(user_id: int, field_id: int | None, level: str, code: str, message: str, check_id: int | None = None) -> None:
    with get_conn() as conn:
        existing = conn.execute(
            """
            SELECT id FROM farm_alerts
            WHERE user_id=? AND field_id IS ? AND code=? AND handled=0
            """,
            (user_id, field_id, code),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE farm_alerts SET ts=?, level=?, message=?, check_id=? WHERE id=?",
                (utc_now(), level, message, check_id, existing["id"]),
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
    thresholds = get_thresholds(user_id, int(reading["field_id"]))
    field = get_field(user_id, int(reading["field_id"]))
    field_name = field["name"] if field else "Field"
    if reading.get("moisture") is not None and float(reading["moisture"]) >= float(thresholds["moisture_min"]):
        with get_conn() as conn:
            conn.execute(
                "UPDATE farm_alerts SET handled=1 WHERE user_id=? AND field_id=? AND code='moisture_low' AND handled=0",
                (user_id, int(reading["field_id"])),
            )
    if reading.get("moisture") is not None and float(reading["moisture"]) < float(thresholds["moisture_min"]):
        add_alert(
            user_id,
            int(reading["field_id"]),
            "act",
            "moisture_low",
                f"{field_name}: soil moisture is below the watering line set for this field.",
        )
    if reading.get("temperature") is not None and float(reading["temperature"]) > float(thresholds["temp_max"]):
        add_alert(
            user_id,
            int(reading["field_id"]),
            "watch",
            "temp_high",
            f"{field_name}: temperature {reading['temperature']} is above the set line {thresholds['temp_max']}.",
        )
    if reading.get("humidity") is not None and float(reading["humidity"]) > float(thresholds["humidity_max"]):
        add_alert(
            user_id,
            int(reading["field_id"]),
            "watch",
            "humidity_high",
            f"{field_name}: humidity {reading['humidity']} is above the set line {thresholds['humidity_max']}.",
        )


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
