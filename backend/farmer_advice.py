"""Plain-language farmer advice built only from a workload result.

This module does not place workloads and does not invent agronomic claims.
It restates the flags and measurements already present in the output.
"""

from __future__ import annotations

from typing import Any

DISEASE_CAUTION = (
    "This is only a photo suggestion, not a diagnosis. "
    "Please check with an agriculture expert."
)


def _num(value: Any, digits: int = 1) -> str | None:
    if value is None:
        return None
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return None


def advice_from_result(workload_type: str, output: dict[str, Any] | None) -> dict[str, Any]:
    if not output:
        return {
            "level": "watch",
            "code": "no_result",
            "facts": {},
            "caution": None,
        }

    if workload_type == "W1":
        alert = bool(output.get("alert"))
        return {
            "level": "act" if alert else "good",
            "code": "weather_alert" if alert else "weather_ok",
            "facts": {
                "mean_c": _num(output.get("mean_c")),
                "mean_humidity_pct": _num(output.get("mean_humidity_pct")),
                "rain_mm_sum": _num(output.get("rain_mm_sum")),
                "alert_reason": output.get("alert_reason"),
            },
            "caution": output.get("threshold_note"),
        }

    if workload_type == "W2":
        irrigate = bool(output.get("irrigate"))
        return {
            "level": "act" if irrigate else "good",
            "code": "water_yes" if irrigate else "water_no",
            "facts": {
                "mean_moisture_m3m3": _num(output.get("mean_moisture_m3m3"), 3),
                "alert_reason": output.get("alert_reason"),
            },
            "caution": output.get("threshold_note"),
        }

    if workload_type == "W3":
        return {
            "level": "watch",
            "code": "photo_summary",
            "facts": {
                "batch_size": output.get("batch_size"),
                "greenness_index": _num(output.get("greenness_index")),
                "brown_pixel_ratio": _num(output.get("brown_pixel_ratio"), 3),
            },
            "caution": "This is a photo summary, not a diagnosis.",
        }

    if workload_type == "W4":
        prediction = str(output.get("prediction") or "unknown")
        healthy = "healthy" in prediction.lower()
        return {
            "level": "watch",
            "code": "disease_healthy_suggestion" if healthy else "disease_problem_suggestion",
            "facts": {
                "prediction": prediction,
                "confidence": _num(output.get("confidence"), 2),
            },
            "caution": DISEASE_CAUTION,
        }

    if workload_type == "W5":
        return {
            "level": "watch",
            "code": "farm_summary",
            "facts": {
                "rows": output.get("rows"),
                "mean_yield_kg": _num(output.get("mean_yield_kg")),
                "highest_mean_yield_variety": output.get("highest_mean_yield_variety"),
                "recommendation": output.get("recommendation"),
            },
            "caution": None,
        }

    if workload_type == "W6":
        coverage = output.get("vegetation_coverage")
        coverage_pct = None
        if coverage is not None:
            try:
                coverage_pct = f"{float(coverage) * 100:.1f}"
            except (TypeError, ValueError):
                coverage_pct = None
        return {
            "level": "watch",
            "code": "field_from_above",
            "facts": {
                "vegetation_coverage_pct": coverage_pct,
                "width": output.get("width"),
                "height": output.get("height"),
            },
            "caution": output.get("note"),
        }

    return {
        "level": "watch",
        "code": "no_result",
        "facts": {},
        "caution": None,
    }
