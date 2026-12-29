"""Runtime configuration loaded from environment variables and an optional .env file.

Secrets are never given a source-code default. Copy .env.example to .env and set
EDGECLOUD_API_TOKEN before starting either service.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
ML_DIR = ROOT_DIR / "ml"
FRONTEND_DIR = ROOT_DIR / "frontend"
DATA_DIR = ROOT_DIR / "data"
DATASETS_DIR = DATA_DIR / "datasets"
SAMPLES_DIR = DATA_DIR / "samples"
RESULTS_DIR = DATA_DIR / "results"
IMAGES_DIR = DATA_DIR / "images"
RUNTIME_DIR = DATA_DIR / "runtime"
UPLOADS_DIR = RUNTIME_DIR / "uploads"
MODELS_DIR = ML_DIR / "models"
DISEASE_MODEL_DIR = MODELS_DIR / "disease"
LEAF_GATE_DIR = MODELS_DIR / "leaf_gate"
DB_PATH = DATA_DIR / "edgecloud.db"
NETWORK_PROFILE_PATH = RUNTIME_DIR / "network_profile.json"
LOAD_PROFILE_PATH = RUNTIME_DIR / "load_profile.json"
DATASET_PATH = DATASETS_DIR / "placement_dataset.csv"
EXPERIMENT_CSV_PATH = DATASETS_DIR / "experiment_results.csv"
ENV_PATH = ROOT_DIR / ".env"


def _read_env_text(path: Path) -> str:
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "utf-8", "utf-16"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for raw in _read_env_text(path).splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv(ENV_PATH)


def _env(name: str, default: str) -> str:
    return os.getenv(name, default)


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def require_api_token() -> str:
    token = (os.getenv("EDGECLOUD_API_TOKEN") or "").strip()
    if not token or token in {"replace-with-a-long-random-token", "changeme"}:
        raise RuntimeError(
            "EDGECLOUD_API_TOKEN is missing. Copy .env.example to .env and set a private token, "
            "or run python scripts/run_local.py which creates .env for a local demo."
        )
    return token


# Read lazily through require_api_token() so importing config does not crash tests
# that set the environment variable first. Modules that need the token call this.
API_TOKEN = (os.getenv("EDGECLOUD_API_TOKEN") or "").strip()

EDGE_HOST = _env("EDGE_HOST", "127.0.0.1")
EDGE_PORT = _env_int("EDGE_PORT", 8000)
CLOUD_HOST = _env("CLOUD_HOST", "127.0.0.1")
CLOUD_PORT = _env_int("CLOUD_PORT", 8001)
CLOUD_URL = _env("CLOUD_URL", f"http://127.0.0.1:{CLOUD_PORT}").rstrip("/")

# software: measure the real HTTP path, then add the selected continuum preset
# delay and upload cap. measured: use only the live probe (two-machine or tc/netem).
NETWORK_MODE = _env("NETWORK_MODE", "software").strip().lower()
# process: CPU/RAM of this service, so a shared laptop does not mix Edge and Cloud.
# host: whole-machine CPU/RAM, appropriate when each node is a separate computer.
NODE_METRICS = _env("NODE_METRICS", "process").strip().lower()
EDGE_CPU_AFFINITY = _env("EDGE_CPU_AFFINITY", "").strip()
EDGE_MEMORY_BUDGET_MB = _env_float("EDGE_MEMORY_BUDGET_MB", 1024.0)
CLOUD_MEMORY_BUDGET_MB = _env_float("CLOUD_MEMORY_BUDGET_MB", 2048.0)
# Extra real compute passes on the Edge node. Kept for a manual override.
# The local demo uses EDGE_SLOWDOWN_FACTOR instead. See docs/EXPERIMENT_DESIGN.md.
EDGE_COMPUTE_PASSES = max(1, _env_int("EDGE_COMPUTE_PASSES", 1))
# Tarek et al., Electronics 2022: MobileNetV3 Small 251 ms on Raspberry Pi 4 and
# 66 ms on the workstation. The local demo repeats Edge work to this ratio.
EDGE_SLOWDOWN_FACTOR = max(1.0, _env_float("EDGE_SLOWDOWN_FACTOR", 251.0 / 66.0))
MONITOR_INTERVAL_SEC = _env_float("MONITOR_INTERVAL_SEC", 1.0)
REQUIRE_CONFIRMATION = _env_bool("REQUIRE_CONFIRMATION", False)
DASHBOARD_AUTO_LOGIN = _env_bool("DASHBOARD_AUTO_LOGIN", False)
CORS_ORIGINS = [item.strip() for item in _env("CORS_ORIGINS", "").split(",") if item.strip()]
RANDOM_SEED = 42

WORKLOAD_TYPES = ("W1", "W2", "W3", "W4", "W5", "W6")
WORKLOAD_LABELS = {
    "W1": "Temperature / humidity processing",
    "W2": "Soil-moisture monitoring",
    "W3": "Agricultural image processing",
    "W4": "Crop-disease image classification",
    "W5": "Farm-data analysis",
    "W6": "UAV / drone image processing",
}
STRATEGIES = ("cloud_only", "edge_only", "rule_based", "ml_based")
STRATEGY_LABELS = {
    "cloud_only": "Cloud-only",
    "edge_only": "Edge-only",
    "rule_based": "Rule-based",
    "ml_based": "ML-based adaptive",
}

# Documented rule-based thresholds used by the baseline strategy.
RULE_SMALL_KB = 80.0
RULE_LARGE_KB = 180.0
RULE_STRICT_DEADLINE_MS = 500.0
RULE_ACCEPTABLE_LATENCY_MS = 80.0
RULE_EDGE_CPU_HIGH = 70.0
RULE_CLOUD_CPU_OK = 80.0

FEATURE_COLUMNS = [
    "edge_cpu",
    "edge_ram",
    "edge_cpu_avg",
    "edge_ram_avg",
    "cloud_cpu",
    "cloud_ram",
    "cloud_cpu_avg",
    "cloud_ram_avg",
    "latency_ms",
    "bandwidth_mbps",
    "connectivity",
    "workload_size_kb",
    "workload_type_code",
    "urgency",
    "deadline_ms",
]


def ensure_directories() -> None:
    for path in (
        DATA_DIR,
        DATASETS_DIR,
        RESULTS_DIR,
        IMAGES_DIR,
        RUNTIME_DIR,
        UPLOADS_DIR,
        MODELS_DIR,
        SAMPLES_DIR,
    ):
        path.mkdir(parents=True, exist_ok=True)
