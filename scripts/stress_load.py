"""Apply Edge/Cloud CPU and RAM load through the running Edge API."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.api_support import client, edge_url


def main() -> None:
    parser = argparse.ArgumentParser(description="Set artificial Edge/Cloud load")
    parser.add_argument("--edge-url", default=None)
    parser.add_argument("--edge-cpu", type=int, default=0)
    parser.add_argument("--edge-ram", type=int, default=0)
    parser.add_argument("--cloud-cpu", type=int, default=0)
    parser.add_argument("--cloud-ram", type=int, default=0)
    args = parser.parse_args()
    payload = {
        "edge_cpu_target": args.edge_cpu,
        "edge_ram_target": args.edge_ram,
        "cloud_cpu_target": args.cloud_cpu,
        "cloud_ram_target": args.cloud_ram,
    }
    with client(timeout=10.0) as http:
        response = http.post(f"{args.edge_url or edge_url()}/api/load", json=payload)
        response.raise_for_status()
        print(json.dumps(response.json(), indent=2))


if __name__ == "__main__":
    main()
