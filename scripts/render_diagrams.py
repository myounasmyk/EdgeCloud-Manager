"""Render Graphviz sources in docs/diagrams/src to PNG files."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "diagrams" / "src"
OUT = ROOT / "docs" / "diagrams"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for source in sorted(SRC.glob("*.dot")):
        target = OUT / f"{source.stem}.png"
        subprocess.check_call(["dot", "-Tpng", str(source), "-o", str(target)])
        print(f"Wrote {target}")


if __name__ == "__main__":
    main()
