"""Measure the reused disease model on PlantVillage and PlantDoc images.

This script does not train a model. It runs the same ONNX inference path used
by workload W4 and writes the measured accuracy to data/results/.

The PlantVillage slice can overlap the model's training distribution. The
PlantDoc test images are field-condition photographs from a different dataset.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import RESULTS_DIR, SAMPLES_DIR, ensure_directories
from backend.disease_model import predict_image


def evaluate(folder: Path, note: str) -> dict:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    rows = []
    correct = 0
    per_class = Counter()
    per_class_correct = Counter()
    for item in manifest:
        image = Image.open(folder / item["file"]).convert("RGB")
        prediction = predict_image(image)
        expected = item["model_label"]
        ok = prediction["prediction"] == expected
        correct += int(ok)
        per_class[expected] += 1
        per_class_correct[expected] += int(ok)
        rows.append(
            {
                "file": item["file"],
                "expected": expected,
                "prediction": prediction["prediction"],
                "confidence": prediction["confidence"],
                "correct": ok,
            }
        )
    total = len(rows)
    return {
        "model": "imaflower/plantvillage-mobilenetv3",
        "sample": str(folder.relative_to(ROOT)),
        "images": total,
        "correct": correct,
        "accuracy": round(correct / total, 4) if total else None,
        "note": note,
        "per_class": {
            label: {
                "images": per_class[label],
                "correct": per_class_correct[label],
                "accuracy": round(per_class_correct[label] / per_class[label], 4),
            }
            for label in sorted(per_class)
        },
        "rows": rows,
    }


def main() -> None:
    ensure_directories()
    plantvillage = evaluate(
        SAMPLES_DIR / "plantvillage_eval",
        (
            "PlantVillage listing slice, files 13-20 of each of the 15 class listings. "
            "The reused model was trained on PlantVillage, so this score can overlap the training distribution. "
            "It is not a field-photo result and it is not the accuracy printed on the model card."
        ),
    )
    plantdoc_dir = SAMPLES_DIR / "plantdoc_eval"
    plantdoc = None
    if (plantdoc_dir / "manifest.json").exists():
        plantdoc = evaluate(
            plantdoc_dir,
            (
                "PlantDoc official test images whose class names map onto the 15 model labels. "
                "PlantDoc photographs were collected in field conditions and are not the PlantVillage training set. "
                "Classes with no PlantDoc test folder, including potato healthy, spider mites and target spot, are omitted."
            ),
        )
    report = {
        "model": "imaflower/plantvillage-mobilenetv3",
        "plantvillage_overlap_warning": plantvillage["note"],
        "plantvillage": {key: value for key, value in plantvillage.items() if key != "rows"},
        "plantdoc": None if plantdoc is None else {key: value for key, value in plantdoc.items() if key != "rows"},
        "primary_accuracy": None if plantdoc is None else plantdoc["accuracy"],
        "primary_sample": None if plantdoc is None else plantdoc["sample"],
    }
    out = RESULTS_DIR / "disease_model_eval.json"
    out.write_text(
        json.dumps({**report, "plantvillage_rows": plantvillage["rows"], "plantdoc_rows": None if plantdoc is None else plantdoc["rows"]}, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
