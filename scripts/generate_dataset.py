"""Generate a labelled EDGE/CLOUD dataset from live Edge and Cloud measurements."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import DATASET_PATH, FEATURE_COLUMNS, RANDOM_SEED, WORKLOAD_TYPES, ensure_directories
from backend.workloads import SIZE_CLASSES
from scripts.api_support import client, edge_url

NETWORK_CYCLE = ["normal", "fiveg", "fourg", "rural", "poor", "disconnected"]
LOAD_CYCLE = [
    {"name": "idle", "edge_cpu_target": 0, "edge_ram_target": 0, "cloud_cpu_target": 0, "cloud_ram_target": 0},
    {"name": "edge_busy", "edge_cpu_target": 70, "edge_ram_target": 35, "cloud_cpu_target": 10, "cloud_ram_target": 10},
    {"name": "cloud_busy", "edge_cpu_target": 15, "edge_ram_target": 10, "cloud_cpu_target": 85, "cloud_ram_target": 30},
]


def generate(repeats: int = 1, seed: int = RANDOM_SEED, base_url: str | None = None) -> pd.DataFrame:
    ensure_directories()
    base_url = base_url or edge_url()
    rows = []
    counter = 0
    with client(timeout=180.0) as http:
        health = http.get(f"{base_url}/health")
        health.raise_for_status()
        for load in LOAD_CYCLE:
            http.post(f"{base_url}/api/load", json={k: load[k] for k in load if k != "name"}).raise_for_status()
            time.sleep(2.0)
            for net_name in NETWORK_CYCLE:
                http.post(f"{base_url}/api/network", json={"preset": net_name}).raise_for_status()
                time.sleep(0.2)
                for workload_type in WORKLOAD_TYPES:
                    for size_class in SIZE_CLASSES:
                        for repeat in range(repeats):
                            counter += 1
                            urgency = "high" if workload_type in {"W1", "W2"} and size_class == "small" else None
                            payload = {
                                "workload_type": workload_type,
                                "size_class": size_class,
                                "urgency": urgency,
                                "seed": seed + counter,
                            }
                            response = http.post(f"{base_url}/api/benchmark", json=payload)
                            response.raise_for_status()
                            body = response.json()
                            features = body["features"]
                            edge_run = body["edge_run"]
                            cloud_run = body["cloud_run"]
                            row = {
                                **features,
                                "workload_id": body["workload"]["id"],
                                "workload_type": workload_type,
                                "size_class": size_class,
                                "urgency_label": body["workload"]["urgency"],
                                "network_preset": net_name,
                                "load_profile": load["name"],
                                "repeat": repeat,
                                "edge_completion_ms": edge_run.get("completion_ms"),
                                "cloud_completion_ms": cloud_run.get("completion_ms"),
                                "edge_processing_ms": edge_run.get("processing_ms"),
                                "cloud_processing_ms": cloud_run.get("processing_ms"),
                                "cloud_transfer_bytes": cloud_run.get("data_transfer_bytes") or 0,
                                "label": body["label"],
                            }
                            rows.append(row)
                            if counter % 25 == 0:
                                print(f"dataset rows: {counter}", flush=True)
        http.post(f"{base_url}/api/network", json={"preset": "normal"})
        http.post(
            f"{base_url}/api/load",
            json={"edge_cpu_target": 0, "edge_ram_target": 0, "cloud_cpu_target": 0, "cloud_ram_target": 0},
        )

    frame = pd.DataFrame(rows)
    DATASET_PATH.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(DATASET_PATH, index=False)
    print(f"Wrote {len(frame)} rows to {DATASET_PATH}")
    print(frame["label"].value_counts().to_string())
    missing = [column for column in FEATURE_COLUMNS if column not in frame.columns]
    if missing:
        raise RuntimeError(f"Missing feature columns: {missing}")
    return frame


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate labelled placement dataset from live measurements")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--seed", type=int, default=RANDOM_SEED)
    parser.add_argument("--edge-url", default=None)
    args = parser.parse_args()
    generate(repeats=args.repeats, seed=args.seed, base_url=args.edge_url)


if __name__ == "__main__":
    main()
