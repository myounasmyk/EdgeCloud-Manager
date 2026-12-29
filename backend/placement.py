"""Four placement strategies with fallback and human-selectable control."""

from __future__ import annotations

from typing import Any

from backend.config import (
    RULE_ACCEPTABLE_LATENCY_MS,
    RULE_CLOUD_CPU_OK,
    RULE_EDGE_CPU_HIGH,
    RULE_LARGE_KB,
    RULE_SMALL_KB,
    RULE_STRICT_DEADLINE_MS,
    STRATEGIES,
)
from ml.explain import explain_rule
from ml.inference import predict


def rule_based(features: dict[str, Any]) -> tuple[str, str]:
    """Deterministic baseline. Thresholds are listed in the README and SRS."""
    if not int(features.get("connectivity") or 0):
        location = "EDGE"
    elif (
        float(features.get("workload_size_kb") or 0) <= RULE_SMALL_KB
        and float(features.get("deadline_ms") or 0) <= RULE_STRICT_DEADLINE_MS
    ):
        location = "EDGE"
    elif (
        float(features.get("workload_size_kb") or 0) >= RULE_LARGE_KB
        and float(features.get("latency_ms") or 0) <= RULE_ACCEPTABLE_LATENCY_MS
        and float(features.get("cloud_cpu") or 0) < RULE_CLOUD_CPU_OK
    ):
        location = "CLOUD"
    elif (
        float(features.get("edge_cpu") or 0) >= RULE_EDGE_CPU_HIGH
        and float(features.get("cloud_cpu") or 0) < RULE_CLOUD_CPU_OK
    ):
        location = "CLOUD"
    else:
        location = "EDGE"
    return location, explain_rule(features, location)


def recommend(strategy: str, features: dict[str, Any]) -> dict[str, Any]:
    if strategy not in STRATEGIES:
        raise ValueError(f"Unknown strategy: {strategy}")

    if strategy == "cloud_only":
        if int(features.get("connectivity") or 0):
            return {
                "location": "CLOUD",
                "explanation": "Recommended Location: CLOUD. Cloud-only sends every reachable workload to the Cloud.",
                "confidence": 1.0,
                "source": strategy,
            }
        return {
            "location": "EDGE",
            "explanation": "Recommended Location: EDGE. Cloud-only fell back because the Cloud is unreachable.",
            "confidence": 1.0,
            "source": strategy,
        }

    if strategy == "edge_only":
        return {
            "location": "EDGE",
            "explanation": "Recommended Location: EDGE. Edge-only keeps every workload on the Edge node.",
            "confidence": 1.0,
            "source": strategy,
        }

    if strategy == "rule_based":
        location, explanation = rule_based(features)
        return {"location": location, "explanation": explanation, "confidence": 1.0, "source": strategy}

    prediction = predict(features)
    if not prediction["available"]:
        location, explanation = rule_based(features)
        return {
            "location": location,
            "explanation": explanation + " ML model unavailable, so the rule-based fallback was used.",
            "confidence": 0.5,
            "source": "rule_fallback",
        }
    location = prediction["location"]
    explanation = prediction["explanation"]
    source = prediction.get("model") or "ml_based"
    if location == "CLOUD" and not int(features.get("connectivity") or 0):
        location = "EDGE"
        explanation = "Recommended Location: EDGE. Model suggested Cloud, but connectivity is lost."
        source = "ml_fallback"
    return {
        "location": location,
        "explanation": explanation,
        "confidence": prediction["confidence"],
        "source": source,
    }
