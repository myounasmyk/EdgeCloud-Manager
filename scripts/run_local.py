"""Start Cloud worker and Edge service together for a local demo."""

from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.ensure_env import ensure_env


def wait_for(url: str, timeout: float = 25.0) -> None:
    deadline = time.time() + timeout
    last_error = None
    with httpx.Client(timeout=1.5, trust_env=False) as http:
        while time.time() < deadline:
            try:
                response = http.get(url)
                if response.status_code < 500:
                    return
            except Exception as exc:  # noqa: BLE001
                last_error = exc
            time.sleep(0.3)
    raise RuntimeError(f"Timed out waiting for {url}: {last_error}")


def service_env(role: str) -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    if role == "edge":
        env["OMP_NUM_THREADS"] = "1"
        env["OPENBLAS_NUM_THREADS"] = "1"
        env["MKL_NUM_THREADS"] = "1"
        env["NUMEXPR_NUM_THREADS"] = "1"
    return env


def main() -> None:
    parser = argparse.ArgumentParser(description="Run EdgeCloud Manager locally")
    parser.add_argument("--skip-bootstrap", action="store_true")
    args = parser.parse_args()

    ensure_env(local_demo=True)
    # Reload config after .env creation.
    from backend.config import CLOUD_PORT, DATASET_PATH, EDGE_PORT, MODELS_DIR

    python = sys.executable
    if not args.skip_bootstrap and (not DATASET_PATH.exists() or not (MODELS_DIR / "best_model.joblib").exists()):
        print("No trained model found. Start the services, then run: python scripts/reproduce.py")

    cloud = subprocess.Popen([python, "-m", "backend.cloud_app"], cwd=ROOT, env=service_env("cloud"))
    edge = None
    try:
        wait_for(f"http://127.0.0.1:{CLOUD_PORT}/health")
        edge = subprocess.Popen([python, "-m", "backend.edge_app"], cwd=ROOT, env=service_env("edge"))
        wait_for(f"http://127.0.0.1:{EDGE_PORT}/health")
        print(f"Cloud worker: http://127.0.0.1:{CLOUD_PORT}", flush=True)
        print(f"Dashboard:    http://127.0.0.1:{EDGE_PORT}", flush=True)
        print("Local demo login is automatic on this computer. Press Ctrl+C to stop.", flush=True)
        while True:
            if cloud.poll() is not None:
                raise RuntimeError("Cloud worker exited unexpectedly")
            if edge.poll() is not None:
                raise RuntimeError("Edge service exited unexpectedly")
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping services...")
    finally:
        for proc in (edge, cloud):
            if proc and proc.poll() is None:
                if sys.platform == "win32":
                    proc.terminate()
                else:
                    proc.send_signal(signal.SIGTERM)
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()


if __name__ == "__main__":
    main()
