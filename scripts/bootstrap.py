"""Create sample images. Dataset generation and training are done by reproduce.py."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import ensure_directories
from backend.workloads import persist_sample_image


def main() -> None:
    ensure_directories()
    persist_sample_image("W3", "medium", 11)
    persist_sample_image("W4", "medium", 12)
    persist_sample_image("W6", "medium", 13)
    print("Sample images written to data/images.")
    print("To regenerate measurements and models, start from the README and run:")
    print("  python scripts/reproduce.py")


if __name__ == "__main__":
    main()
