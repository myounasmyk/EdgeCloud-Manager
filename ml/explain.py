"""Per-decision explanations for the trained placement models.

The text is built from the model that actually produced the recommendation:
decision-tree path, random-forest vote, or logistic-regression contributions.
Fixed rule thresholds are used only for the rule-based baseline.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from backend.config import (
    FEATURE_COLUMNS,
    RULE_ACCEPTABLE_LATENCY_MS,
    RULE_CLOUD_CPU_OK,
    RULE_EDGE_CPU_HIGH,
    RULE_LARGE_KB,
    RULE_SMALL_KB,
    RULE_STRICT_DEADLINE_MS,
)
from ml.features import features_to_frame

FEATURE_LABELS = {
    "edge_cpu": "Edge CPU",
    "edge_ram": "Edge RAM",
    "edge_cpu_avg": "Edge CPU average",
    "edge_ram_avg": "Edge RAM average",
    "cloud_cpu": "Cloud CPU",
    "cloud_ram": "Cloud RAM",
    "cloud_cpu_avg": "Cloud CPU average",
    "cloud_ram_avg": "Cloud RAM average",
    "latency_ms": "latency",
    "bandwidth_mbps": "bandwidth",
    "connectivity": "connectivity",
    "workload_size_kb": "workload size",
    "workload_type_code": "workload type",
    "urgency": "urgency",
    "deadline_ms": "deadline",
}


def _label(name: str) -> str:
    return FEATURE_LABELS.get(name, name)


def range_notes(features: dict[str, Any], ranges: dict[str, Any] | None) -> list[str]:
    notes = []
    if not ranges:
        return notes
    for name in ("edge_cpu", "edge_ram", "cloud_cpu", "cloud_ram", "latency_ms", "bandwidth_mbps"):
        bounds = ranges.get(name)
        if not bounds:
            continue
        value = float(features.get(name) or 0.0)
        if value < float(bounds["min"]) or value > float(bounds["max"]):
            notes.append(f"{_label(name)} {value:.1f} is outside the training range {bounds['min']}–{bounds['max']}")
    return notes


def explain_rule(features: dict[str, Any], location: str) -> str:
    reasons: list[str] = []
    if not int(features.get("connectivity") or 0):
        reasons.append("Cloud connectivity is lost")
    if (
        float(features.get("workload_size_kb") or 0) <= RULE_SMALL_KB
        and float(features.get("deadline_ms") or 0) <= RULE_STRICT_DEADLINE_MS
    ):
        reasons.append("the workload is small and the deadline is strict")
    if float(features.get("workload_size_kb") or 0) >= RULE_LARGE_KB:
        reasons.append("the workload is large")
    if float(features.get("edge_cpu") or 0) >= RULE_EDGE_CPU_HIGH:
        reasons.append("Edge CPU is at or above 70%")
    if float(features.get("latency_ms") or 0) > RULE_ACCEPTABLE_LATENCY_MS:
        reasons.append(f"Edge–Cloud latency is above {RULE_ACCEPTABLE_LATENCY_MS:.0f} ms")
    if float(features.get("cloud_cpu") or 0) >= RULE_CLOUD_CPU_OK:
        reasons.append("Cloud CPU is at or above 80%")
    if not reasons:
        reasons.append("no offload rule matched, so the baseline keeps the task on the Edge")
    prefix = "Recommended Location: EDGE" if location == "EDGE" else "Recommended Location: CLOUD"
    return f"{prefix}. Rule-based reasons: " + "; ".join(reasons[:4]) + "."


def _tree_path(model: Any, features: dict[str, Any]) -> list[str]:
    frame = features_to_frame([features])
    tree = model.tree_
    node = 0
    steps = []
    values = frame.iloc[0]
    while tree.feature[node] >= 0:
        feature_index = int(tree.feature[node])
        name = FEATURE_COLUMNS[feature_index]
        threshold = float(tree.threshold[node])
        value = float(values[name])
        if value <= threshold:
            steps.append(f"{_label(name)} {value:.2f} <= {threshold:.2f}")
            node = int(tree.children_left[node])
        else:
            steps.append(f"{_label(name)} {value:.2f} > {threshold:.2f}")
            node = int(tree.children_right[node])
        if len(steps) >= 4:
            break
    return steps


def explain_decision_tree(model: Any, features: dict[str, Any], location: str, confidence: float | None) -> str:
    path = _tree_path(model, features)
    prefix = f"Recommended Location: {location}."
    detail = " Decision path: " + "; ".join(path) + "." if path else ""
    conf = f" Confidence {confidence:.2f}." if confidence is not None else ""
    return prefix + detail + conf


def explain_random_forest(model: Any, features: dict[str, Any], location: str, confidence: float | None) -> str:
    frame = features_to_frame([features])
    votes = {"EDGE": 0, "CLOUD": 0}
    feature_hits: dict[str, int] = {}
    for estimator in model.estimators_:
        pred = int(estimator.predict(frame)[0])
        votes["CLOUD" if pred == 1 else "EDGE"] += 1
        tree = estimator.tree_
        node = 0
        seen = set()
        values = frame.iloc[0]
        while tree.feature[node] >= 0:
            name = FEATURE_COLUMNS[int(tree.feature[node])]
            seen.add(name)
            if float(values[name]) <= float(tree.threshold[node]):
                node = int(tree.children_left[node])
            else:
                node = int(tree.children_right[node])
        for name in seen:
            feature_hits[name] = feature_hits.get(name, 0) + 1
    ranked = sorted(feature_hits, key=feature_hits.get, reverse=True)[:3]
    used = ", ".join(_label(name) for name in ranked) if ranked else "the live feature vector"
    prefix = f"Recommended Location: {location}."
    vote = f" {votes['EDGE']} of {len(model.estimators_)} trees voted EDGE and {votes['CLOUD']} voted CLOUD."
    detail = f" Features most often used on those paths: {used}."
    conf = f" Confidence {confidence:.2f}." if confidence is not None else ""
    return prefix + vote + detail + conf


def explain_logistic(model: Any, features: dict[str, Any], location: str, confidence: float | None) -> str:
    frame = features_to_frame([features])
    scaled = model.named_steps["scaler"].transform(frame)[0]
    coef = model.named_steps["clf"].coef_[0]
    contributions = scaled * coef
    order = np.argsort(np.abs(contributions))[::-1][:3]
    parts = []
    for index in order:
        name = FEATURE_COLUMNS[int(index)]
        direction = "CLOUD" if contributions[index] > 0 else "EDGE"
        parts.append(f"{_label(name)} pushes toward {direction}")
    prefix = f"Recommended Location: {location}."
    detail = " Strongest contributions for this sample: " + "; ".join(parts) + "."
    conf = f" Confidence {confidence:.2f}." if confidence is not None else ""
    return prefix + detail + conf


def explain_model(
    model_name: str,
    model: Any,
    features: dict[str, Any],
    location: str,
    confidence: float | None,
    ranges: dict[str, Any] | None = None,
) -> str:
    if model_name == "decision_tree":
        text = explain_decision_tree(model, features, location, confidence)
    elif model_name == "logistic_regression":
        text = explain_logistic(model, features, location, confidence)
    else:
        text = explain_random_forest(model, features, location, confidence)
    notes = range_notes(features, ranges)
    if notes:
        text += " Note: " + "; ".join(notes[:2]) + "."
    return text
