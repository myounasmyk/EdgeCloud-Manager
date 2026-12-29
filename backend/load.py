"""Controllable CPU and RAM load for Edge or Cloud experiments.

The load runs inside the target service process, so the matching monitor can
observe it. Profiles are applied through the local API, which lets a two-machine
setup change Cloud load without sharing a disk.
"""

from __future__ import annotations

import json
import math
import multiprocessing
import threading
import time
from typing import Any

import psutil

from backend.config import LOAD_PROFILE_PATH, ensure_directories

_STOP = threading.Event()
_THREADS: list[threading.Thread] = []
_PROCESSES: list[multiprocessing.Process] = []
_PROCESS_STOP: Any = None
_MEMORY_BLOCKS: list[bytearray] = []


def default_profile() -> dict[str, int]:
    return {
        "edge_cpu_target": 0,
        "edge_ram_target": 0,
        "cloud_cpu_target": 0,
        "cloud_ram_target": 0,
    }


def load_profile() -> dict[str, Any]:
    ensure_directories()
    if not LOAD_PROFILE_PATH.exists():
        save_profile(default_profile())
    try:
        data = json.loads(LOAD_PROFILE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        data = default_profile()
    merged = default_profile()
    merged.update({k: int(data.get(k, 0) or 0) for k in merged})
    return merged


def save_profile(profile: dict[str, Any]) -> dict[str, Any]:
    ensure_directories()
    merged = default_profile()
    merged.update({k: int(profile.get(k, 0) or 0) for k in merged})
    LOAD_PROFILE_PATH.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    return merged


def _busy_loop(stop_event: threading.Event, duty: float) -> None:
    duty = max(0.05, min(0.95, duty))
    slice_s = 0.05
    while not stop_event.is_set():
        end = time.perf_counter() + slice_s * duty
        while time.perf_counter() < end and not stop_event.is_set():
            pass
        time.sleep(slice_s * (1.0 - duty))


def _busy_process(stop_event: Any, duty: float) -> None:
    """Occupy CPU. A separate process is required because Python threads share the GIL."""
    duty = max(0.05, min(1.0, float(duty)))
    while not stop_event.is_set():
        if duty >= 0.98:
            end = time.perf_counter() + 0.2
            while time.perf_counter() < end and not stop_event.is_set():
                pass
            continue
        slice_s = 0.05
        end = time.perf_counter() + slice_s * duty
        while time.perf_counter() < end and not stop_event.is_set():
            pass
        time.sleep(slice_s * (1.0 - duty))


def apply_local_load(cpu_target: int, ram_target: int) -> dict[str, int]:
    """Apply load inside the current Edge or Cloud process."""
    global _THREADS, _MEMORY_BLOCKS, _PROCESSES, _PROCESS_STOP
    stop_local_load()
    cpu_target = max(0, min(95, int(cpu_target)))
    ram_target = max(0, min(90, int(ram_target)))
    _STOP.clear()
    if cpu_target > 5:
        try:
            allowed = max(1, len(psutil.Process().cpu_affinity()))
        except (AttributeError, psutil.Error):
            allowed = psutil.cpu_count() or 1
        # Threads alone stayed near one core because of the GIL.
        # On this evaluation VM, one busy process per core stayed near 68% host CPU,
        # so an overload target of 80% or more starts two extra workers.
        if cpu_target >= 80:
            workers = allowed + 2
            duty = 1.0
        elif cpu_target >= 40:
            workers = allowed
            duty = 1.0
        else:
            workers = 1
            duty = cpu_target / 100.0
        _PROCESS_STOP = multiprocessing.Event()
        for _ in range(workers):
            process = multiprocessing.Process(target=_busy_process, args=(_PROCESS_STOP, duty), daemon=True)
            process.start()
            _PROCESSES.append(process)
    if ram_target > 5:
        # Keep allocations modest so a student laptop stays stable.
        megabytes = int(24 + ram_target * 1.5)
        try:
            _MEMORY_BLOCKS.append(bytearray(megabytes * 1024 * 1024))
        except MemoryError:
            _MEMORY_BLOCKS.append(bytearray(16 * 1024 * 1024))
    return {
        "cpu_target": cpu_target,
        "ram_target": ram_target,
        "workers": len(_PROCESSES),
        "ram_blocks_mb": sum(len(b) for b in _MEMORY_BLOCKS) // (1024 * 1024),
    }


def stop_local_load() -> None:
    global _THREADS, _MEMORY_BLOCKS, _PROCESSES, _PROCESS_STOP
    _STOP.set()
    for thread in _THREADS:
        thread.join(timeout=0.2)
    _THREADS = []
    if _PROCESS_STOP is not None:
        _PROCESS_STOP.set()
    for process in _PROCESSES:
        process.join(timeout=0.4)
        if process.is_alive():
            process.terminate()
            process.join(timeout=0.4)
    _PROCESSES = []
    _PROCESS_STOP = None
    _MEMORY_BLOCKS = []
    _STOP.clear()


def apply_profile_for(node: str) -> dict[str, Any]:
    profile = load_profile()
    if node == "edge":
        applied = apply_local_load(profile["edge_cpu_target"], profile["edge_ram_target"])
    else:
        applied = apply_local_load(profile["cloud_cpu_target"], profile["cloud_ram_target"])
    return {"profile": profile, "applied": applied}
