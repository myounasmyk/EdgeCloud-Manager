"""Farmer-facing units and validation.

Moisture is stored internally as a fraction (0.15 means 15%). Farmers type
percent. Values greater than 1 are treated as percent so a CSV can use either
15 or 0.15. Humidity stays in percent. Temperature is stored in Celsius and
rainfall in millimetres.
"""

from __future__ import annotations

from typing import Any


def normalize_moisture(value: float | None) -> float | None:
    if value is None:
        return None
    number = float(value)
    if number < 0:
        raise ValueError("Soil moisture cannot be below 0.")
    if number > 1:
        if number > 100:
            raise ValueError("Soil moisture should be between 0 and 100%.")
        return round(number / 100.0, 4)
    return round(number, 4)


def validate_reading(
    *,
    moisture: float | None = None,
    temperature: float | None = None,
    humidity: float | None = None,
    rainfall: float | None = None,
    moisture_is_percent: bool = False,
) -> dict[str, float | None]:
    if moisture is not None:
        raw = float(moisture)
        if moisture_is_percent:
            if raw < 0 or raw > 100:
                raise ValueError("Soil moisture should be between 0 and 100%.")
            moisture = round(raw / 100.0, 4)
        else:
            moisture = normalize_moisture(raw)
    if humidity is not None and not 0 <= float(humidity) <= 100:
        raise ValueError("Humidity should be between 0 and 100%.")
    if temperature is not None and not -20 <= float(temperature) <= 60:
        raise ValueError("Temperature should be between -20 and 60 °C.")
    if rainfall is not None and not 0 <= float(rainfall) <= 500:
        raise ValueError("Rainfall should be between 0 and 500 mm.")
    return {
        "moisture": moisture,
        "temperature": None if temperature is None else float(temperature),
        "humidity": None if humidity is None else float(humidity),
        "rainfall": None if rainfall is None else float(rainfall),
    }


def moisture_percent(value: float | None) -> float | None:
    if value is None:
        return None
    number = float(value)
    return round(number * 100.0, 1) if number <= 1 else round(number, 1)


def public_reading(reading: dict[str, Any] | None) -> dict[str, Any] | None:
    if not reading:
        return None
    item = dict(reading)
    item["moisture_percent"] = moisture_percent(reading.get("moisture"))
    return item
