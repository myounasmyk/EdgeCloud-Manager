"""ML decision engine: return an explainable EDGE/CLOUD recommendation."""

from __future__ import annotations

from typing import Any

from ml.explain import explain_rule
from ml.inference import load_metrics, predict, reload_models
from ml.train import train_and_evaluate


class DecisionEngine:
    """Online wrapper around the trained placement classifiers."""

    def __init__(self) -> None:
        self.reload()

    def reload(self) -> None:
        reload_models()

    def metrics(self) -> dict[str, Any]:
        return load_metrics()

    def train(self) -> dict[str, Any]:
        report = train_and_evaluate()
        self.reload()
        return report

    def recommend(self, features: dict[str, Any]) -> dict[str, Any]:
        prediction = predict(features)
        location = prediction.get("location") or "EDGE"
        explanation = prediction.get("explanation") or explain_rule(features, location)
        if location == "CLOUD" and not int(features.get("connectivity") or 0):
            location = "EDGE"
            explanation = (
                "Recommended Location: EDGE. The model suggested Cloud, but connectivity is lost, "
                "so the Edge fallback was used."
            )
        return {
            "available": bool(prediction.get("available")),
            "location": location,
            "confidence": prediction.get("confidence"),
            "explanation": explanation,
            "model": prediction.get("model"),
        }


ENGINE = DecisionEngine()
