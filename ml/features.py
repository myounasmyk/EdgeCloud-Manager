"""Feature-vector construction for placement classification."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from backend.config import FEATURE_COLUMNS
from backend.workloads import TYPE_CODE, URGENCY_CODE

__all__ = ["FEATURE_COLUMNS", "build_feature_vector", "features_to_frame", "vector_to_array"]


def build_feature_vector(
    edge_metrics: dict[str, Any],
    cloud_metrics: dict[str, Any],
    network: dict[str, Any],
    spec: dict[str, Any],
) -> dict[str, float]:
    """Combine Edge, Cloud, network and workload values into the model feature vector."""
    connectivity = int(network.get("connectivity") or 0)
    latency = network.get("latency_ms")
    if latency is None:
        latency = 9999.0 if not connectivity else 0.0
    bandwidth = network.get("bandwidth_mbps")
    if bandwidth is None:
        bandwidth = 0.0
    return {
        "edge_cpu": float(edge_metrics.get("cpu") or 0.0),
        "edge_ram": float(edge_metrics.get("ram") or 0.0),
        "edge_cpu_avg": float(edge_metrics.get("cpu_avg") or edge_metrics.get("cpu") or 0.0),
        "edge_ram_avg": float(edge_metrics.get("ram_avg") or edge_metrics.get("ram") or 0.0),
        "cloud_cpu": float(cloud_metrics.get("cpu") or 0.0),
        "cloud_ram": float(cloud_metrics.get("ram") or 0.0),
        "cloud_cpu_avg": float(cloud_metrics.get("cpu_avg") or cloud_metrics.get("cpu") or 0.0),
        "cloud_ram_avg": float(cloud_metrics.get("ram_avg") or cloud_metrics.get("ram") or 0.0),
        "latency_ms": float(latency),
        "bandwidth_mbps": float(bandwidth),
        "connectivity": float(connectivity),
        "workload_size_kb": float(spec.get("size_kb") or 0.0),
        "workload_type_code": float(spec.get("type_code") or TYPE_CODE.get(spec.get("workload_type", "W1"), 1)),
        "urgency": float(spec.get("urgency_code") or URGENCY_CODE.get(spec.get("urgency", "medium"), 2)),
        "deadline_ms": float(spec.get("deadline_ms") or 1000.0),
    }


def features_to_frame(rows: list[dict[str, Any]] | pd.DataFrame) -> pd.DataFrame:
    frame = pd.DataFrame(rows)
    for column in FEATURE_COLUMNS:
        if column not in frame.columns:
            frame[column] = 0.0
    return frame[FEATURE_COLUMNS].astype(float)


def vector_to_array(features: dict[str, Any]) -> np.ndarray:
    return np.array([[float(features.get(column, 0.0)) for column in FEATURE_COLUMNS]], dtype=float)
