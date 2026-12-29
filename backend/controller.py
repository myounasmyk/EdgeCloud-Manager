"""Placement controller for ML, rule-based, Cloud-only and Edge-only strategies."""

from __future__ import annotations

from typing import Any

from backend.config import STRATEGIES
from backend.executor import execute_local, execute_on_cloud
from backend.placement import recommend
from ml.engine import ENGINE


class PlacementController:
    """Apply the operator-selected strategy and dispatch the workload."""

    def __init__(self, strategy: str = "ml_based") -> None:
        self.strategy = strategy if strategy in STRATEGIES else "ml_based"

    def set_strategy(self, strategy: str) -> str:
        if strategy not in STRATEGIES:
            raise ValueError(f"Unknown strategy: {strategy}")
        self.strategy = strategy
        return self.strategy

    def recommend(self, features: dict[str, Any], strategy: str | None = None) -> dict[str, Any]:
        selected = strategy or self.strategy
        if selected == "ml_based":
            prediction = ENGINE.recommend(features)
            if prediction["available"]:
                return {
                    "location": prediction["location"],
                    "explanation": prediction["explanation"],
                    "confidence": prediction["confidence"],
                    "source": prediction.get("model") or "ml_based",
                }
        return recommend(selected, features)

    def dispatch(self, spec: dict[str, Any], location: str) -> dict[str, Any]:
        """Execute locally or remotely. Cloud failure falls back to Edge."""
        location = location.upper()
        if location == "CLOUD":
            execution = execute_on_cloud(spec)
            if not execution["success"]:
                fallback = execute_local(spec, "EDGE")
                fallback["fallback_from"] = "CLOUD"
                fallback["fallback_reason"] = execution.get("error")
                fallback["location"] = "EDGE"
                return fallback
            return execution
        return execute_local(spec, "EDGE")
