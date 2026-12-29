"""Generate agricultural workloads W1–W6 and optionally submit them to the Edge API."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import WORKLOAD_TYPES
from backend.workloads import SIZE_CLASSES, URGENCY_LEVELS, build_workload_spec, persist_sample_image, public_spec
from scripts.api_support import client, edge_url


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate smart-agriculture workloads")
    parser.add_argument("--type", choices=WORKLOAD_TYPES, default="W2")
    parser.add_argument("--size", choices=SIZE_CLASSES, default="medium")
    parser.add_argument("--urgency", choices=URGENCY_LEVELS, default=None)
    parser.add_argument("--count", type=int, default=1)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--submit", action="store_true")
    parser.add_argument("--edge-url", default=None)
    args = parser.parse_args()

    created = []
    http = client(timeout=30.0) if args.submit else None
    try:
        for index in range(args.count):
            seed = None if args.seed is None else args.seed + index
            spec = build_workload_spec(args.type, args.size, args.urgency, seed)
            if args.type in {"W3", "W4", "W6"}:
                spec["image_path"] = persist_sample_image(args.type, args.size, spec["payload_seed"])
            visible = public_spec(spec)
            created.append(visible)
            print(json.dumps(visible, indent=2))
            if http is not None:
                response = http.post(
                    f"{args.edge_url or edge_url()}/api/workloads",
                    json={
                        "workload_type": spec["workload_type"],
                        "size_class": spec["size_class"],
                        "urgency": spec["urgency"],
                        "seed": spec["payload_seed"],
                    },
                )
                response.raise_for_status()
                print(json.dumps(response.json(), indent=2))
    finally:
        if http is not None:
            http.close()

    out = ROOT / "data" / "datasets" / "generated_workloads.json"
    out.write_text(json.dumps(created, indent=2), encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
