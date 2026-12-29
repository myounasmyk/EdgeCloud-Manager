"""End-to-end demo: health checks, four strategies, and one live placement."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import CLOUD_PORT, EDGE_PORT, STRATEGIES, STRATEGY_LABELS
from scripts.api_support import client


def _require(response, label: str) -> dict:
    try:
        response.raise_for_status()
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(f"{label} failed: {exc}") from exc
    return response.json()


def run(edge_url: str, cloud_url: str, execute: bool) -> int:
    print("EdgeCloud Manager end-to-end demo")
    print("Developers: Sajid Hussain, Muhammad Salman, Younas Khan")
    print()

    with client(timeout=30.0) as http:
        edge = _require(http.get(f"{edge_url}/health"), "Edge health")
        cloud = _require(http.get(f"{cloud_url}/health"), "Cloud health")
        print(f"Edge service:  {edge}")
        print(f"Cloud worker:  {cloud}")

        status = _require(http.get(f"{edge_url}/api/status"), "Dashboard status")
        print(
            "Live metrics:  "
            f"Edge CPU {status['edge']['cpu']}% / RAM {status['edge']['ram']}% · "
            f"Cloud CPU {status['cloud']['cpu']}% / RAM {status['cloud']['ram']}% · "
            f"latency {status['network'].get('latency_ms')} ms"
        )
        print()

        sample = {"workload_type": "W2", "size_class": "small", "urgency": "high"}
        print("Four-strategy snapshot for W2 small / high urgency (no execution):")
        for strategy in STRATEGIES:
            result = _require(http.post(f"{edge_url}/api/decide", json={**sample, "strategy": strategy}), f"{strategy} decide")
            rec = result["recommendation"]
            print(f"  {STRATEGY_LABELS.get(strategy, strategy):18} -> {rec['location']:5}  {rec['explanation']}")

        print()
        heavy = {"workload_type": "W6", "size_class": "large", "urgency": "low"}
        print("Four-strategy snapshot for W6 large / low urgency (no execution):")
        for strategy in STRATEGIES:
            result = _require(http.post(f"{edge_url}/api/decide", json={**heavy, "strategy": strategy}), f"{strategy} decide")
            rec = result["recommendation"]
            print(f"  {STRATEGY_LABELS.get(strategy, strategy):18} -> {rec['location']:5}  {rec['explanation']}")

        if execute:
            print()
            print("Executing W2 with the ML-based strategy...")
            placed = _require(
                http.post(f"{edge_url}/api/workloads", json={**sample, "strategy": "ml_based", "confirm": False}),
                "workload execution",
            )
            execution = placed.get("execution") or {}
            print(
                f"  recommended {placed['recommendation']['location']} · "
                f"executed {execution.get('location')} in {execution.get('completion_ms')} ms"
            )
            print(f"  {placed['recommendation']['explanation']}")

        http.post(f"{edge_url}/api/strategy", json={"strategy": "ml_based", "require_confirmation": False})

    print()
    print(f"Dashboard: {edge_url}")
    print("Demo completed successfully.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a short EdgeCloud Manager demonstration")
    parser.add_argument("--edge-url", default=f"http://127.0.0.1:{EDGE_PORT}")
    parser.add_argument("--cloud-url", default=f"http://127.0.0.1:{CLOUD_PORT}")
    parser.add_argument("--skip-execute", action="store_true")
    args = parser.parse_args()
    raise SystemExit(run(args.edge_url, args.cloud_url, execute=not args.skip_execute))


if __name__ == "__main__":
    main()
