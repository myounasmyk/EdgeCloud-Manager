"""Network measurement and optional continuum-link emulation.

The Edge node always probes the Cloud over HTTP and records the real round-trip
time and a short download bandwidth sample. NETWORK_MODE=software then adds the
configured extra delay and bandwidth cap, which is how a single-laptop demo
represents a farm link. NETWORK_MODE=measured reports only the probe, for two
machines or for a link already shaped with Linux tc/netem.
"""

from __future__ import annotations

import json
import threading
import time
from typing import Any

from backend.auth import auth_headers
from backend.config import CLOUD_URL, NETWORK_MODE, NETWORK_PROFILE_PATH, SAMPLES_DIR, ensure_directories
from backend.http_client import get_client

_PROBE_LOCK = threading.Lock()
_PROBE_CACHE: dict[str, Any] = {"ts": 0.0, "value": None}

def _load_trace_presets() -> dict[str, dict]:
    """Load the locked continuum presets from the shipped scenario file."""
    path = SAMPLES_DIR / "network_presets.json"
    fallback = {
        "normal": {"latency_ms": 20.6, "bandwidth_mbps": 20.0, "connected": True, "packet_loss": 0.0},
        "fiveg": {"latency_ms": 32.6, "bandwidth_mbps": 22.6, "connected": True, "packet_loss": 0.0},
        "fourg": {"latency_ms": 45.3, "bandwidth_mbps": 8.8, "connected": True, "packet_loss": 0.0},
        "rural": {"latency_ms": 126.0, "bandwidth_mbps": 8.389, "connected": True, "packet_loss": 0.0},
        "poor": {"latency_ms": 423.0, "bandwidth_mbps": 1.049, "connected": True, "packet_loss": 0.0},
        "high_latency": {"latency_ms": 423.0, "bandwidth_mbps": 8.389, "connected": True, "packet_loss": 0.0},
        "low_bandwidth": {"latency_ms": 126.0, "bandwidth_mbps": 1.049, "connected": True, "packet_loss": 0.0},
        "disconnected": {"latency_ms": 0.0, "bandwidth_mbps": 0.0, "connected": False, "packet_loss": 1.0},
    }
    if not path.exists():
        return fallback
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return fallback
    presets = {}
    for name, values in (data.get("presets") or {}).items():
        presets[name] = {
            "latency_ms": float(values.get("latency_ms") or 0),
            "bandwidth_mbps": float(values.get("bandwidth_mbps") or 0),
            "connected": bool(values.get("connected")),
            "packet_loss": float(values.get("packet_loss") or 0),
        }
    return presets or fallback


PRESETS = _load_trace_presets()

DEFAULT_PROFILE = {
    **PRESETS["normal"],
    "preset": "normal",
}


def load_profile() -> dict[str, Any]:
    ensure_directories()
    if not NETWORK_PROFILE_PATH.exists():
        save_profile(DEFAULT_PROFILE)
    try:
        data = json.loads(NETWORK_PROFILE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        data = dict(DEFAULT_PROFILE)
    profile = dict(DEFAULT_PROFILE)
    profile.update(data)
    profile["latency_ms"] = float(profile.get("latency_ms") or 0)
    profile["bandwidth_mbps"] = float(profile.get("bandwidth_mbps") or 0)
    profile["connected"] = bool(profile.get("connected"))
    profile["packet_loss"] = float(profile.get("packet_loss") or 0)
    return profile


def save_profile(profile: dict[str, Any]) -> dict[str, Any]:
    ensure_directories()
    merged = dict(DEFAULT_PROFILE)
    merged.update(profile)
    if profile.get("preset") in PRESETS:
        merged.update(PRESETS[profile["preset"]])
        merged["preset"] = profile["preset"]
    NETWORK_PROFILE_PATH.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    with _PROBE_LOCK:
        _PROBE_CACHE["ts"] = 0.0
        _PROBE_CACHE["value"] = None
    return merged


def transfer_seconds(num_bytes: int, bandwidth_mbps: float) -> float:
    if bandwidth_mbps <= 0:
        return 0.0
    return (max(0, num_bytes) * 8) / (bandwidth_mbps * 1_000_000)


def apply_software_link(num_bytes: int, measured_transfer_s: float, profile: dict[str, Any] | None = None) -> dict[str, float]:
    """Add emulated latency and any missing bandwidth wait after a real transfer.

    The payload has already moved over HTTP. If the measured transfer was faster
    than the configured rural bandwidth, the caller waits for the difference so
    the recorded completion time matches the selected scenario.
    """
    profile = profile or load_profile()
    extra_latency_s = 0.0
    bandwidth_wait_s = 0.0
    if NETWORK_MODE == "software" and profile.get("connected"):
        extra_latency_s = max(0.0, float(profile["latency_ms"])) / 1000.0
        target = transfer_seconds(num_bytes, float(profile["bandwidth_mbps"]))
        bandwidth_wait_s = max(0.0, target - max(0.0, measured_transfer_s))
        wait_s = extra_latency_s + bandwidth_wait_s
        if wait_s > 0:
            time.sleep(wait_s)
    return {
        "emulated_latency_ms": round(extra_latency_s * 1000.0, 3),
        "bandwidth_wait_ms": round(bandwidth_wait_s * 1000.0, 3),
    }


def probe_cloud(timeout: float = 3.0, cache_ttl: float = 1.0) -> dict[str, Any]:
    """Measure HTTP RTT and bandwidth, then apply the active network mode."""
    now = time.time()
    with _PROBE_LOCK:
        cached = _PROBE_CACHE["value"]
        if cached and now - float(_PROBE_CACHE["ts"]) < cache_ttl:
            return dict(cached)

    profile = load_profile()
    base = {
        "network_mode": NETWORK_MODE,
        "emulation": profile,
        "measured_rtt_ms": None,
        "measured_bandwidth_mbps": None,
    }
    if not profile["connected"]:
        result = {
            **base,
            "latency_ms": None,
            "bandwidth_mbps": 0.0,
            "connectivity": 0,
            "cloud_reachable": False,
            "error": "Cloud marked unreachable by the network profile",
        }
        with _PROBE_LOCK:
            _PROBE_CACHE["ts"] = time.time()
            _PROBE_CACHE["value"] = result
        return dict(result)

    started = time.perf_counter()
    try:
        client = get_client()
        ping = client.get(f"{CLOUD_URL}/health", timeout=timeout)
        ping.raise_for_status()
        rtt_ms = (time.perf_counter() - started) * 1000.0

        payload_size = 32 * 1024
        blob_started = time.perf_counter()
        blob = client.get(
            f"{CLOUD_URL}/probe/bytes",
            params={"size": payload_size},
            headers=auth_headers(),
            timeout=timeout,
        )
        blob.raise_for_status()
        elapsed = max(time.perf_counter() - blob_started, 1e-6)
        measured_mbps = (len(blob.content) * 8) / elapsed / 1_000_000

        if NETWORK_MODE == "software":
            effective_latency = rtt_ms + float(profile["latency_ms"])
            cap = float(profile["bandwidth_mbps"])
            effective_bw = min(measured_mbps, cap) if cap > 0 else measured_mbps
        else:
            effective_latency = rtt_ms
            effective_bw = measured_mbps

        result = {
            **base,
            "latency_ms": round(effective_latency, 2),
            "bandwidth_mbps": round(max(effective_bw, 0.1), 3),
            "connectivity": 1,
            "cloud_reachable": True,
            "measured_rtt_ms": round(rtt_ms, 2),
            "measured_bandwidth_mbps": round(measured_mbps, 3),
        }
    except Exception as exc:  # noqa: BLE001 - a failed probe must not crash the Edge service
        result = {
            **base,
            "latency_ms": None,
            "bandwidth_mbps": 0.0,
            "connectivity": 0,
            "cloud_reachable": False,
            "error": str(exc),
        }

    with _PROBE_LOCK:
        _PROBE_CACHE["ts"] = time.time()
        _PROBE_CACHE["value"] = result
    return dict(result)
