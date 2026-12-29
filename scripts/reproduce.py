"""Regenerate the dataset, retrain the models and rerun the four-strategy experiments.

One command for the project team:

    python scripts/reproduce.py

The script starts local Edge and Cloud services if they are not already running,
records the machine it ran on, and writes CSV tables and PNG graphs under data/.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx
import psutil

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.ensure_env import ensure_env
from scripts.run_local import service_env, wait_for


def machine_record() -> dict:
    return {
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "hostname": platform.node(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "cpu_count": psutil.cpu_count() or 1,
        "memory_total_mb": round(psutil.virtual_memory().total / (1024 * 1024), 1),
        "processor": platform.processor(),
        "network_mode": os.getenv("NETWORK_MODE", "software"),
        "metrics_mode": os.getenv("NODE_METRICS", "process"),
        "edge_cpu_affinity": os.getenv("EDGE_CPU_AFFINITY", ""),
        "edge_compute_passes": os.getenv("EDGE_COMPUTE_PASSES", "1"),
        "edge_slowdown_factor": os.getenv("EDGE_SLOWDOWN_FACTOR", str(251.0 / 66.0)),
        "notes": (
            "Edge and Cloud ran as two local processes unless CLOUD_URL pointed at another host. "
            "NETWORK_MODE=software means HTTP transfer was real and the selected continuum preset latency and upload cap were added. "
            "EDGE_SLOWDOWN_FACTOR repeats Edge work to the published Raspberry Pi 4 / workstation ratio. "
            "NETWORK_MODE=measured means only the live probe was used."
        ),
    }


def services_up(edge_port: int, cloud_port: int) -> bool:
    try:
        with httpx.Client(timeout=1.5, trust_env=False) as http:
            edge = http.get(f"http://127.0.0.1:{edge_port}/health")
            cloud = http.get(f"http://127.0.0.1:{cloud_port}/health")
            return edge.status_code == 200 and cloud.status_code == 200
    except httpx.HTTPError:
        return False


def main() -> None:
    parser = argparse.ArgumentParser(description="Regenerate dataset, models and experiment results")
    parser.add_argument("--dataset-repeats", type=int, default=1)
    parser.add_argument("--experiment-repeats", type=int, default=3)
    parser.add_argument("--skip-dataset", action="store_true")
    parser.add_argument("--skip-experiments", action="store_true")
    args = parser.parse_args()

    ensure_env(local_demo=True)
    from backend.config import CLOUD_PORT, EDGE_PORT, RESULTS_DIR, ensure_directories
    from backend.config import _load_dotenv, ENV_PATH
    _load_dotenv(ENV_PATH)

    ensure_directories()
    started_here = False
    cloud = edge = None
    python = sys.executable
    if not services_up(EDGE_PORT, CLOUD_PORT):
        cloud = subprocess.Popen([python, "-m", "backend.cloud_app"], cwd=ROOT, env=service_env("cloud"))
        wait_for(f"http://127.0.0.1:{CLOUD_PORT}/health")
        edge = subprocess.Popen([python, "-m", "backend.edge_app"], cwd=ROOT, env=service_env("edge"))
        wait_for(f"http://127.0.0.1:{EDGE_PORT}/health")
        started_here = True
        time.sleep(1.0)

    try:
        record = machine_record()
        (RESULTS_DIR / "machine.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        if not args.skip_dataset:
            subprocess.check_call(
                [python, str(ROOT / "scripts" / "generate_dataset.py"), "--repeats", str(args.dataset_repeats)],
                cwd=ROOT,
            )
            subprocess.check_call([python, "-m", "ml.train"], cwd=ROOT)
            subprocess.check_call([python, str(ROOT / "scripts" / "plot_eda.py")], cwd=ROOT)
        if not args.skip_experiments:
            subprocess.check_call(
                [
                    python,
                    str(ROOT / "scripts" / "run_experiments.py"),
                    "--clear",
                    "--repeats",
                    str(args.experiment_repeats),
                ],
                cwd=ROOT,
            )
        print("Reproduction finished. See data/datasets, data/results and ml/models.")
    finally:
        if started_here:
            for proc in (edge, cloud):
                if proc and proc.poll() is None:
                    proc.send_signal(signal.SIGTERM)
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()


if __name__ == "__main__":
    main()
