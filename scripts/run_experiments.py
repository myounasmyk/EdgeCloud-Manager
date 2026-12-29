"""Compare Cloud-only, Edge-only, rule-based and ML-based placement."""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import EXPERIMENT_CSV_PATH, RANDOM_SEED, RESULTS_DIR, STRATEGIES, ensure_directories
from backend import db
from scripts.api_support import client, edge_url
from scripts.plot_results import plot_strategy_comparison

SCENARIOS = {
    "A_normal": {
        "network": "normal",
        "load": {"edge_cpu_target": 0, "edge_ram_target": 0, "cloud_cpu_target": 0, "cloud_ram_target": 0},
        "mix": [("W1", "small", "medium"), ("W2", "small", "high"), ("W3", "medium", "medium"), ("W5", "medium", "low")],
    },
    "B_edge_overloaded": {
        "network": "normal",
        "load": {"edge_cpu_target": 70, "edge_ram_target": 30, "cloud_cpu_target": 10, "cloud_ram_target": 10},
        "mix": [("W3", "large", "medium"), ("W4", "medium", "medium"), ("W5", "large", "low"), ("W6", "medium", "low")],
    },
    "C_cloud_overloaded": {
        "network": "normal",
        "load": {"edge_cpu_target": 15, "edge_ram_target": 10, "cloud_cpu_target": 85, "cloud_ram_target": 25},
        "mix": [("W2", "small", "high"), ("W3", "medium", "medium"), ("W4", "medium", "high"), ("W5", "medium", "low")],
    },
    "D_poor_network": {
        "network": "poor",
        "load": {"edge_cpu_target": 20, "edge_ram_target": 15, "cloud_cpu_target": 15, "cloud_ram_target": 10},
        "mix": [("W2", "small", "high"), ("W3", "large", "medium"), ("W6", "large", "low"), ("W5", "large", "low")],
    },
    "E_disconnected": {
        "network": "disconnected",
        "load": {"edge_cpu_target": 10, "edge_ram_target": 10, "cloud_cpu_target": 10, "cloud_ram_target": 10},
        "mix": [("W1", "small", "high"), ("W2", "small", "high"), ("W4", "medium", "medium")],
    },
    "F_mixed_dynamic": {
        "network": "fourg",
        "load": {"edge_cpu_target": 35, "edge_ram_target": 20, "cloud_cpu_target": 25, "cloud_ram_target": 15},
        "mix": [
            ("W1", "small", "medium"),
            ("W2", "medium", "high"),
            ("W3", "medium", "medium"),
            ("W4", "large", "medium"),
            ("W5", "large", "low"),
            ("W6", "medium", "low"),
        ],
    },
}

QUICK_SCENARIOS = ("A_normal", "D_poor_network", "E_disconnected")
STRATEGY_ORDER = ("ml_based", "rule_based", "cloud_only", "edge_only")


def _selected_scenarios(names: list[str] | None, quick: bool) -> dict:
    if names:
        unknown = [name for name in names if name not in SCENARIOS]
        if unknown:
            raise SystemExit(f"Unknown scenario(s): {', '.join(unknown)}")
        return {name: SCENARIOS[name] for name in names}
    if quick:
        return {name: SCENARIOS[name] for name in QUICK_SCENARIOS}
    return dict(SCENARIOS)


def _summarise(frame: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    aggregations = {
        "runs": ("workload_id", "count"),
        "avg_completion_ms": ("completion_ms", "mean"),
        "avg_processing_ms": ("processing_ms", "mean"),
        "avg_transfer_bytes": ("data_transfer_bytes", "mean"),
        "deadline_rate": ("met_deadline", "mean"),
        "avg_edge_cpu": ("edge_cpu", "mean"),
        "avg_cloud_cpu": ("cloud_cpu", "mean"),
        "avg_edge_ram": ("edge_ram", "mean"),
        "avg_cloud_ram": ("cloud_ram", "mean"),
        "decision_accuracy": ("decision_correct", "mean"),
    }
    return frame.groupby(group_cols, as_index=False).agg(**aggregations).round(3)


def run(
    base_url: str,
    repeats: int,
    seed: int,
    clear: bool = False,
    quick: bool = False,
    scenarios: list[str] | None = None,
) -> pd.DataFrame:
    ensure_directories()
    db.init_db()
    if clear:
        db.clear_experiments()
        print("Cleared previous experiment rows from SQLite.")

    selected = _selected_scenarios(scenarios, quick)
    rng = random.Random(seed)
    rows: list[dict] = []
    http = client(timeout=180.0)
    try:
        http.get(f"{base_url}/health").raise_for_status()
    except Exception as exc:  # noqa: BLE001
        http.close()
        raise SystemExit(f"Edge service is not reachable at {base_url}: {exc}") from exc

    planned = sum(repeats * len(STRATEGIES) * len(scenario["mix"]) for scenario in selected.values())
    print(f"Running {planned} strategy placements across {len(selected)} scenario(s), repeats={repeats}.")

    try:
        completed = 0
        seed_cursor = seed
        for scenario_name, scenario in selected.items():
            http.post(f"{base_url}/api/network", json={"preset": scenario["network"]}).raise_for_status()
            http.post(f"{base_url}/api/load", json=scenario["load"]).raise_for_status()
            time.sleep(2.0)
            for repeat in range(repeats):
                for workload_type, size_class, urgency in scenario["mix"]:
                    seed_cursor += 1
                    bench = http.post(
                        f"{base_url}/api/benchmark",
                        json={
                            "workload_type": workload_type,
                            "size_class": size_class,
                            "urgency": urgency,
                            "seed": seed_cursor,
                        },
                    )
                    bench.raise_for_status()
                    truth = bench.json()["label"]
                    strategies = list(STRATEGIES)
                    rng.shuffle(strategies)
                    for strategy in strategies:
                        response = http.post(
                            f"{base_url}/api/workloads",
                            json={
                                "workload_type": workload_type,
                                "size_class": size_class,
                                "urgency": urgency,
                                "seed": seed_cursor,
                                "strategy": strategy,
                                "confirm": False,
                            },
                        )
                        response.raise_for_status()
                        body = response.json()
                        execution = body.get("execution") or {}
                        spec = body["workload"]
                        recommended = body["recommendation"]["location"]
                        row = {
                            "scenario": scenario_name,
                            "repeat": repeat,
                            "strategy": strategy,
                            "workload_id": spec["id"],
                            "workload_type": workload_type,
                            "size_class": size_class,
                            "urgency": urgency,
                            "location": execution.get("location"),
                            "recommended": recommended,
                            "explanation": body["recommendation"].get("explanation", ""),
                            "completion_ms": execution.get("completion_ms"),
                            "processing_ms": execution.get("processing_ms"),
                            "data_transfer_bytes": execution.get("data_transfer_bytes") or 0,
                            "met_deadline": int(bool(execution.get("met_deadline"))),
                            "edge_cpu": body["features"]["edge_cpu"],
                            "cloud_cpu": body["features"]["cloud_cpu"],
                            "edge_ram": body["features"]["edge_ram"],
                            "cloud_ram": body["features"]["cloud_ram"],
                            "decision_correct": int(recommended == truth),
                            "ground_truth": truth,
                            "oracle_edge_ms": bench.json()["edge_run"].get("completion_ms"),
                            "oracle_cloud_ms": bench.json()["cloud_run"].get("completion_ms"),
                        }
                        rows.append(row)
                        db.insert_experiment_row(row)
                        completed += 1
                        print(
                            f"[{completed}/{planned}] {scenario_name} · {strategy} · {workload_type} "
                            f"-> {recommended}/{execution.get('location')} truth={truth} "
                            f"({execution.get('completion_ms')} ms)",
                            flush=True,
                        )
    finally:
        try:
            http.post(f"{base_url}/api/network", json={"preset": "normal"})
            http.post(
                f"{base_url}/api/load",
                json={"edge_cpu_target": 0, "edge_ram_target": 0, "cloud_cpu_target": 0, "cloud_ram_target": 0},
            )
            http.post(f"{base_url}/api/strategy", json={"strategy": "ml_based", "require_confirmation": False})
        finally:
            http.close()

    frame = pd.DataFrame(rows)
    if frame.empty:
        raise SystemExit("No experiment rows were collected.")

    EXPERIMENT_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    frame.to_csv(EXPERIMENT_CSV_PATH, index=False)

    scenario_summary = _summarise(frame, ["scenario", "strategy"])
    strategy_summary = _summarise(frame, ["strategy"])
    strategy_summary["strategy"] = pd.Categorical(strategy_summary["strategy"], STRATEGY_ORDER, ordered=True)
    strategy_summary = strategy_summary.sort_values("strategy")

    scenario_path = RESULTS_DIR / "strategy_comparison.csv"
    overall_path = RESULTS_DIR / "strategy_comparison_overall.csv"
    scenario_summary.to_csv(scenario_path, index=False)
    strategy_summary.to_csv(overall_path, index=False)
    (RESULTS_DIR / "strategy_comparison.json").write_text(
        json.dumps(
            {
                "by_scenario": json.loads(scenario_summary.to_json(orient="records")),
                "by_strategy": json.loads(strategy_summary.to_json(orient="records")),
                "repeats": repeats,
                "scenarios": list(selected),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    plot_strategy_comparison(strategy_summary, scenario_summary)

    print("\nPer-strategy averages:")
    print(strategy_summary.to_string(index=False))
    print(f"\nWrote {EXPERIMENT_CSV_PATH}")
    print(f"Wrote {scenario_path}")
    print(f"Wrote {overall_path}")
    return frame


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare four placement strategies with controlled scenarios")
    parser.add_argument("--edge-url", default=None)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--seed", type=int, default=RANDOM_SEED)
    parser.add_argument("--clear", action="store_true")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--scenarios", nargs="+", choices=sorted(SCENARIOS))
    args = parser.parse_args()
    run(args.edge_url or edge_url(), args.repeats, args.seed, clear=args.clear, quick=args.quick, scenarios=args.scenarios)


if __name__ == "__main__":
    main()
