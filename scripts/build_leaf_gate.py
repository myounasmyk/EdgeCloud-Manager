"""Train the leaf-photo linear probe on frozen MobileNetV2 embeddings.

This script does not train a deep network. It expects local copies of
PlantDoc and the ImageNet sample images used for the documented evaluation.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
FEATURE_MODEL = ROOT / "ml" / "models" / "leaf_gate" / "mobilenetv2_features.onnx"
PROBE_PATH = ROOT / "ml" / "models" / "leaf_gate" / "probe.npz"
MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}


def image_paths(folder: Path) -> list[Path]:
    return sorted(
        path
        for path in folder.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
    )


def embed_path(session: ort.InferenceSession, path: Path) -> np.ndarray:
    image = Image.open(path).convert("RGB")
    width, height = image.size
    if width < height:
        new_width, new_height = 256, max(256, int(round(height * 256 / width)))
    else:
        new_height, new_width = 256, max(256, int(round(width * 256 / height)))
    image = image.resize((new_width, new_height), Image.Resampling.BILINEAR)
    left = max(0, (new_width - 224) // 2)
    top = max(0, (new_height - 224) // 2)
    image = image.crop((left, top, left + 224, top + 224))
    array = np.asarray(image).astype(np.float32) / 255.0
    array = (array - MEAN) / STD
    array = np.transpose(array, (2, 0, 1))[None]
    input_name = session.get_inputs()[0].name
    return session.run(None, {input_name: array})[0][0].astype(np.float32)


def split(items: list[Path], fractions: tuple[float, ...], rng: np.random.Generator) -> list[list[Path]]:
    index = np.arange(len(items))
    rng.shuffle(index)
    cuts = np.cumsum([int(fraction * len(items)) for fraction in fractions[:-1]])
    parts: list[list[Path]] = []
    start = 0
    for cut in list(cuts) + [len(items)]:
        parts.append([items[i] for i in index[start:cut]])
        start = cut
    return parts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plantdoc-train", type=Path, required=True)
    parser.add_argument("--imagenet-samples", type=Path, required=True)
    args = parser.parse_args()

    session = ort.InferenceSession(str(FEATURE_MODEL), providers=["CPUExecutionProvider"])
    plantvillage = image_paths(ROOT / "data" / "samples" / "plantvillage")
    plantvillage_eval = image_paths(ROOT / "data" / "samples" / "plantvillage_eval")
    plantdoc_train = image_paths(args.plantdoc_train)
    imagenet = sorted(args.imagenet_samples.glob("*.JPEG"))
    uav = image_paths(ROOT / "data" / "samples" / "uav")

    rng = np.random.default_rng(11)
    imagenet_train, _imagenet_cal, _imagenet_report = split(imagenet, (0.70, 0.15, 0.15), rng)
    plantdoc_fit, _plantdoc_cal = split(plantdoc_train, (0.85, 0.15), rng)
    _pve_cal, _pve_report = split(plantvillage_eval, (0.5, 0.5), rng)
    uav_train = uav[:8]

    leaf_paths = plantvillage + plantdoc_fit
    nonleaf_paths = imagenet_train + uav_train
    leaf_x = np.stack([embed_path(session, path) for path in leaf_paths])
    nonleaf_x = np.stack([embed_path(session, path) for path in nonleaf_paths])
    features = np.vstack([leaf_x, nonleaf_x])
    labels = np.array([1] * len(leaf_x) + [0] * len(nonleaf_x))
    scaler = StandardScaler()
    scaled = scaler.fit_transform(features)
    probe = LogisticRegression(max_iter=3000, class_weight="balanced")
    probe.fit(scaled, labels)

    # Threshold is chosen later by scripts/evaluate_leaf_gate.py on the calibration split.
    # The shipped value 0.50 is the calibration operating point documented with the evaluation.
    np.savez(
        PROBE_PATH,
        mean=scaler.mean_,
        scale=scaler.scale_,
        coef=probe.coef_,
        intercept=probe.intercept_,
        threshold=np.array([0.50]),
    )
    print(f"wrote {PROBE_PATH} from {len(leaf_paths)} leaf and {len(nonleaf_paths)} non-leaf training images")


if __name__ == "__main__":
    main()
