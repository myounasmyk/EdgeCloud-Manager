"""Pretrained crop-disease classifier used by workload W4.

The model is the ONNX export of imaflower/plantvillage-mobilenetv3
(MobileNetV3-Small, MIT license). This module only runs inference.
It does not train a new network.
"""

from __future__ import annotations

import json
import threading
from typing import Any

import numpy as np
from PIL import Image

from backend.config import DISEASE_MODEL_DIR

_LOCK = threading.Lock()
_SESSION = None
_CLASS_NAMES: list[str] = []
_CONFIG: dict[str, Any] = {}


def model_available() -> bool:
    return (DISEASE_MODEL_DIR / "model.onnx").exists() and (DISEASE_MODEL_DIR / "class_names.json").exists()


def _load() -> None:
    global _SESSION, _CLASS_NAMES, _CONFIG
    if _SESSION is not None:
        return
    if not model_available():
        raise FileNotFoundError(
            "The pretrained disease model is missing. Run python scripts/fetch_datasets.py "
            "or keep ml/models/disease/model.onnx in the repository sample."
        )
    import onnxruntime as ort

    _CLASS_NAMES = json.loads((DISEASE_MODEL_DIR / "class_names.json").read_text(encoding="utf-8"))
    config_path = DISEASE_MODEL_DIR / "training_config.json"
    _CONFIG = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
    _SESSION = ort.InferenceSession(str(DISEASE_MODEL_DIR / "model.onnx"), providers=["CPUExecutionProvider"])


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


def preprocess(image: Image.Image) -> np.ndarray:
    """Match the published usage: resize shortest edge to 256, centre crop, ImageNet normalise."""
    image = image.convert("RGB")
    image = _resize_shortest(image, 256)
    crop = int(_CONFIG.get("img_size") or 224)
    width, height = image.size
    left = max(0, (width - crop) // 2)
    top = max(0, (height - crop) // 2)
    image = image.crop((left, top, left + crop, top + crop))
    array = np.asarray(image).astype(np.float32) / 255.0
    mean = np.asarray(_CONFIG.get("normalize_mean") or [0.485, 0.456, 0.406], dtype=np.float32)
    std = np.asarray(_CONFIG.get("normalize_std") or [0.229, 0.224, 0.225], dtype=np.float32)
    array = (array - mean) / std
    array = np.transpose(array, (2, 0, 1))
    return array[np.newaxis, ...]


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    exp = np.exp(shifted)
    return exp / np.sum(exp)


def predict_image(image: Image.Image) -> dict[str, Any]:
    with _LOCK:
        _load()
        session = _SESSION
        class_names = list(_CLASS_NAMES)
    tensor = preprocess(image)
    input_name = session.get_inputs()[0].name
    logits = session.run(None, {input_name: tensor})[0][0]
    probabilities = _softmax(np.asarray(logits, dtype=np.float64))
    order = np.argsort(probabilities)[::-1]
    top = [
        {"label": class_names[int(index)], "confidence": round(float(probabilities[int(index)]), 4)}
        for index in order[:3]
    ]
    best = top[0]
    healthy = best["label"].endswith("healthy")
    return {
        "classifier": "imaflower/plantvillage-mobilenetv3",
        "architecture": "MobileNetV3-Small ONNX",
        "prediction": best["label"],
        "confidence": best["confidence"],
        "healthy": healthy,
        "top3": top,
    }
