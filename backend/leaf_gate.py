"""Reject photos that are not a clear leaf before a leaf or disease check.

The gate uses frozen ImageNet MobileNetV2 embeddings and a linear probe.
It does not train a deep network at runtime and it does not change the
disease classifier or the placement models.
"""

from __future__ import annotations

import io
import threading
from typing import Any

import numpy as np
from PIL import Image

from backend.config import MODELS_DIR

LEAF_GATE_DIR = MODELS_DIR / "leaf_gate"
LEAF_PHOTO_REQUIRED = "Please take a clear photo of a single leaf. This photo does not look like a leaf."
LEAF_WORKLOADS = {"W3", "W4"}

_LOCK = threading.Lock()
_SESSION = None
_PROBE: dict[str, np.ndarray] | None = None

_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def model_available() -> bool:
    return (LEAF_GATE_DIR / "mobilenetv2_features.onnx").exists() and (LEAF_GATE_DIR / "probe.npz").exists()


def _load() -> None:
    global _SESSION, _PROBE
    if _SESSION is not None and _PROBE is not None:
        return
    if not model_available():
        raise FileNotFoundError("The leaf-photo checker is missing from ml/models/leaf_gate.")
    import onnxruntime as ort

    _SESSION = ort.InferenceSession(
        str(LEAF_GATE_DIR / "mobilenetv2_features.onnx"),
        providers=["CPUExecutionProvider"],
    )
    loaded = np.load(LEAF_GATE_DIR / "probe.npz")
    _PROBE = {key: loaded[key] for key in loaded.files}


def _resize_shortest(image: Image.Image, size: int) -> Image.Image:
    width, height = image.size
    if width <= 0 or height <= 0:
        raise ValueError("Image has no pixels")
    if width < height:
        new_width = size
        new_height = max(size, int(round(height * size / width)))
    else:
        new_height = size
        new_width = max(size, int(round(width * size / height)))
    return image.resize((new_width, new_height), Image.Resampling.BILINEAR)


def _tensor(image: Image.Image) -> np.ndarray:
    image = _resize_shortest(image.convert("RGB"), 256)
    width, height = image.size
    left = max(0, (width - 224) // 2)
    top = max(0, (height - 224) // 2)
    image = image.crop((left, top, left + 224, top + 224))
    array = np.asarray(image).astype(np.float32) / 255.0
    array = (array - _MEAN) / _STD
    array = np.transpose(array, (2, 0, 1))
    return array[np.newaxis, ...]


def _looks_blank(image: Image.Image) -> bool:
    sample = image.convert("RGB").resize((64, 64), Image.Resampling.BILINEAR)
    pixels = np.asarray(sample).astype(np.float32)
    return float(pixels.std()) < 4.0


def leaf_probability(image: Image.Image) -> float:
    with _LOCK:
        _load()
        session = _SESSION
        probe = _PROBE
    assert session is not None and probe is not None
    input_name = session.get_inputs()[0].name
    vector = session.run(None, {input_name: _tensor(image)})[0][0].astype(np.float64)
    scaled = (vector - probe["mean"]) / probe["scale"]
    logit = float(scaled @ probe["coef"][0] + probe["intercept"][0])
    return float(1.0 / (1.0 + np.exp(-logit)))


def inspect_leaf_image(image: Image.Image) -> dict[str, Any]:
    if _looks_blank(image):
        return {"accepted": False, "probability": 0.0, "reason": "blank"}
    probability = leaf_probability(image)
    threshold = float(_PROBE["threshold"][0]) if _PROBE is not None else 0.5
    return {
        "accepted": probability >= threshold,
        "probability": round(probability, 4),
        "threshold": threshold,
        "reason": "leaf" if probability >= threshold else "not_leaf",
    }


def require_leaf_image(image: Image.Image) -> dict[str, Any]:
    result = inspect_leaf_image(image)
    if not result["accepted"]:
        raise ValueError(LEAF_PHOTO_REQUIRED)
    return result


def require_leaf_bytes(content: bytes) -> dict[str, Any]:
    try:
        image = Image.open(io.BytesIO(content))
        image.load()
    except Exception as exc:  # noqa: BLE001
        raise ValueError("That file is not a photo the app can read.") from exc
    return require_leaf_image(image)


def require_leaf_workload(workload_type: str, content: bytes) -> None:
    if workload_type in LEAF_WORKLOADS:
        require_leaf_bytes(content)
