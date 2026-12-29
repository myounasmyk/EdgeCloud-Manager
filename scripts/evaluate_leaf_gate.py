"""Measure leaf-photo acceptance and non-leaf rejection on held-out images.

The decision threshold is chosen only on the calibration split. Reported
rates use the separate hold-out images.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

from backend.leaf_gate import inspect_leaf_image

ROOT = Path(__file__).resolve().parent.parent
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}
EXCLUDED_COMMONS = {"Spinach_jpg.jpg", "Cabbage_jpg.jpg", "Green_apple_jpg.jpg"}


def image_paths(folder: Path) -> list[Path]:
    return sorted(
        path
        for path in folder.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_SUFFIXES
    )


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


def score_paths(paths: list[Path]) -> list[dict]:
    rows = []
    for path in paths:
        result = inspect_leaf_image(Image.open(path))
        rows.append({"file": path.name, "accepted": result["accepted"], "probability": result["probability"]})
    return rows


def rate(rows: list[dict], expect_leaf: bool) -> dict:
    if not rows:
        return {"n": 0, "rate": None, "correct": 0}
    correct = sum(1 for row in rows if bool(row["accepted"]) is expect_leaf)
    return {"n": len(rows), "correct": correct, "rate": round(correct / len(rows), 4)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plantdoc-train", type=Path, required=True)
    parser.add_argument("--plantdoc-test", type=Path, required=True)
    parser.add_argument("--imagenet-samples", type=Path, required=True)
    parser.add_argument("--commons-holdout", type=Path, required=True)
    args = parser.parse_args()

    plantvillage_eval = image_paths(ROOT / "data" / "samples" / "plantvillage_eval")
    plantdoc_train = image_paths(args.plantdoc_train)
    plantdoc_test = image_paths(args.plantdoc_test)
    imagenet = sorted(args.imagenet_samples.glob("*.JPEG"))
    commons = [path for path in image_paths(args.commons_holdout) if path.name not in EXCLUDED_COMMONS]
    uav = image_paths(ROOT / "data" / "samples" / "uav")

    rng = np.random.default_rng(11)
    _imagenet_train, imagenet_cal, imagenet_report = split(imagenet, (0.70, 0.15, 0.15), rng)
    _plantdoc_fit, plantdoc_cal = split(plantdoc_train, (0.85, 0.15), rng)
    plantvillage_cal, plantvillage_report = split(plantvillage_eval, (0.5, 0.5), rng)
    uav_report = uav[8:]

    calibration = {
        "plantvillage_leaf": rate(score_paths(plantvillage_cal), True),
        "plantdoc_train_leaf": rate(score_paths(plantdoc_cal), True),
        "imagenet_nonleaf": rate(score_paths(imagenet_cal), False),
    }
    report = {
        "plantvillage_leaf_holdout": rate(score_paths(plantvillage_report), True),
        "plantdoc_test_leaf": rate(score_paths(plantdoc_test), True),
        "imagenet_nonleaf_holdout": rate(score_paths(imagenet_report), False),
        "commons_nonleaf_holdout": rate(score_paths(commons), False),
        "uav_field_holdout": rate(score_paths(uav_report), False),
    }
    payload = {
        "method": "Frozen ImageNet MobileNetV2 embeddings with a linear probe. Threshold 0.50 chosen on the calibration split.",
        "threshold": 0.50,
        "calibration": calibration,
        "report": report,
        "notes": [
            "PlantDoc test folder Tomato mold leaf/BIGSD.jpg is a presentation slide, not a leaf photograph.",
            "Commons files Spinach, Cabbage and Green apple were excluded from the non-leaf hold-out because they show leaves.",
            "The gate asks for one clear leaf. UAV field tiles are treated as non-leaf for this check.",
        ],
    }
    out = ROOT / "data" / "results" / "leaf_gate_eval.json"
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
