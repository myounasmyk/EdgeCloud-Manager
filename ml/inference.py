"""Online inference for the selected placement classifier."""

from __future__ import annotations

import json
from typing import Any

import joblib
import numpy as np

from backend.config import MODELS_DIR
from ml.explain import explain_model
from ml.features import features_to_frame
from ml.train import INV_LABEL

_CACHE: dict[str, Any] = {}


def load_metrics() -> dict[str, Any]:
    path = MODELS_DIR / "metrics.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def load_model(name: str = "best_model") -> Any | None:
    if name in _CACHE:
        return _CACHE[name]
    path = MODELS_DIR / f"{name}.joblib"
    if not path.exists():
        return None
    model = joblib.load(path)
    _CACHE[name] = model
    return model


def reload_models() -> None:
    _CACHE.clear()


def predict(features: dict[str, Any]) -> dict[str, Any]:
    model = load_model()
    metrics = load_metrics()
    if model is None:
        return {
            "available": False,
            "location": None,
            "confidence": None,
            "explanation": "No trained model is available. Run training first.",
            "model": None,
        }

    frame = features_to_frame([features])
    pred = int(model.predict(frame)[0])
    location = INV_LABEL.get(pred, "EDGE")
    confidence = None
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(frame)[0]
        confidence = float(np.max(proba))
    model_name = metrics.get("selected_model", "random_forest")
    explanation = explain_model(
        model_name,
        model,
        features,
        location,
        confidence,
        metrics.get("feature_ranges"),
    )
    return {
        "available": True,
        "location": location,
        "confidence": None if confidence is None else round(confidence, 4),
        "explanation": explanation,
        "model": model_name,
    }
