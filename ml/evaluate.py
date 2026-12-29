"""Print saved model evaluation reports."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ml.inference import load_metrics


def main() -> None:
    metrics = load_metrics()
    if not metrics:
        raise SystemExit("No metrics found. Train models first with: python -m ml.train")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
