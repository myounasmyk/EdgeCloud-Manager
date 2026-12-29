"""CPU and RAM monitoring for one Edge or Cloud service.

NODE_METRICS=process measures this service only. That keeps a single-laptop demo
honest, because Edge load must not appear as Cloud load.
NODE_METRICS=host measures the whole machine, which is the right choice when
Edge and Cloud run on two separate computers.
"""

from __future__ import annotations

import os
import threading
import time
from collections import deque
from typing import Any

import psutil

from backend.config import (
    CLOUD_MEMORY_BUDGET_MB,
    EDGE_MEMORY_BUDGET_MB,
    MONITOR_INTERVAL_SEC,
    NODE_METRICS,
)


class ResourceMonitor:
    """Sample node CPU/RAM and keep a short rolling average."""

    def __init__(self, role: str, history: int = 30) -> None:
        self.role = role
        self._lock = threading.Lock()
        self._cpu = deque(maxlen=history)
        self._ram = deque(maxlen=history)
        self._running = False
        self._thread: threading.Thread | None = None
        self._process = psutil.Process(os.getpid())
        self._process.cpu_percent(interval=None)
        self._child_procs: dict[int, psutil.Process] = {}
        psutil.cpu_percent(interval=None)
        self.latest: dict[str, Any] = self._empty()

    def _empty(self) -> dict[str, Any]:
        return {
            "cpu": 0.0,
            "ram": 0.0,
            "cpu_avg": 0.0,
            "ram_avg": 0.0,
            "metrics_mode": NODE_METRICS,
            "role": self.role,
        }

    def _memory_budget_bytes(self) -> float:
        if self.role == "edge" and EDGE_MEMORY_BUDGET_MB > 0:
            return EDGE_MEMORY_BUDGET_MB * 1024 * 1024
        if self.role == "cloud" and CLOUD_MEMORY_BUDGET_MB > 0:
            return CLOUD_MEMORY_BUDGET_MB * 1024 * 1024
        return float(psutil.virtual_memory().total)

    def _read_usage(self) -> tuple[float, float]:
        if NODE_METRICS == "host":
            cpu = float(psutil.cpu_percent(interval=None))
            ram = float(psutil.virtual_memory().percent)
            return cpu, ram

        # Process CPU includes load worker children, then is scaled by the cores
        # this service is allowed to use.
        raw_cpu = float(self._process.cpu_percent(interval=None))
        try:
            children = self._process.children(recursive=True)
        except psutil.Error:
            children = []
        live: dict[int, psutil.Process] = {}
        for child in children:
            try:
                tracked = self._child_procs.get(child.pid)
                if tracked is None:
                    child.cpu_percent(interval=None)
                    live[child.pid] = child
                    continue
                raw_cpu += float(tracked.cpu_percent(interval=None))
                live[child.pid] = tracked
            except psutil.Error:
                continue
        self._child_procs = live
        try:
            allowed = len(self._process.cpu_affinity())
        except (AttributeError, psutil.Error):
            allowed = psutil.cpu_count() or 1
        cpu = max(0.0, min(100.0, raw_cpu / max(allowed, 1)))
        rss = float(self._process.memory_info().rss)
        ram = max(0.0, min(100.0, (rss / self._memory_budget_bytes()) * 100.0))
        return cpu, ram

    def snapshot(self) -> dict[str, Any]:
        cpu, ram = self._read_usage()
        with self._lock:
            self._cpu.append(cpu)
            self._ram.append(ram)
            cpu_avg = sum(self._cpu) / len(self._cpu)
            ram_avg = sum(self._ram) / len(self._ram)
            self.latest = {
                "cpu": round(cpu, 2),
                "ram": round(ram, 2),
                "cpu_avg": round(cpu_avg, 2),
                "ram_avg": round(ram_avg, 2),
                "metrics_mode": NODE_METRICS,
                "role": self.role,
                "cpu_count": psutil.cpu_count() or 1,
                "memory_total_mb": round(psutil.virtual_memory().total / (1024 * 1024), 1),
                "process_rss_mb": round(self._process.memory_info().rss / (1024 * 1024), 1),
            }
            return dict(self.latest)

    def current(self) -> dict[str, Any]:
        """Return the latest background sample, refreshing it if the monitor is idle."""
        with self._lock:
            if self.latest.get("cpu_avg") is not None and self._running:
                return dict(self.latest)
        return self.snapshot()

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self.snapshot()

        def loop() -> None:
            while self._running:
                self.snapshot()
                time.sleep(MONITOR_INTERVAL_SEC)

        self._thread = threading.Thread(target=loop, name=f"{self.role}-monitor", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._running = False
