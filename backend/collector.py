"""Feature-collection pipeline for Edge, Cloud, network and workload state."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from backend import db
from ml.features import build_feature_vector


@dataclass
class FeatureSnapshot:
    edge: dict[str, Any]
    cloud: dict[str, Any]
    network: dict[str, Any]
    workload: dict[str, Any]
    features: dict[str, float]

    def as_dict(self) -> dict[str, Any]:
        return {
            "edge": self.edge,
            "cloud": self.cloud,
            "network": self.network,
            "workload": {key: value for key, value in self.workload.items() if key != "payload"},
            "features": self.features,
        }


class FeatureCollector:
    """Assemble the live feature vector used by the placement controller."""

    def __init__(
        self,
        edge_monitor: Any,
        fetch_cloud_metrics: Callable[[], dict[str, Any]],
        probe_network: Callable[[], dict[str, Any]],
        persist: bool = True,
    ) -> None:
        self.edge_monitor = edge_monitor
        self.fetch_cloud_metrics = fetch_cloud_metrics
        self.probe_network = probe_network
        self.persist = persist

    def collect_runtime(self) -> dict[str, Any]:
        edge = self.edge_monitor.current()
        cloud = self.fetch_cloud_metrics()
        network = self.probe_network()
        if self.persist:
            db.insert_measurement("edge", edge)
            db.insert_measurement("cloud", cloud)
            db.insert_measurement("network", network)
        return {"edge": edge, "cloud": cloud, "network": network}

    def collect(self, spec: dict[str, Any]) -> FeatureSnapshot:
        runtime = self.collect_runtime()
        features = build_feature_vector(runtime["edge"], runtime["cloud"], runtime["network"], spec)
        return FeatureSnapshot(
            edge=runtime["edge"],
            cloud=runtime["cloud"],
            network=runtime["network"],
            workload=spec,
            features=features,
        )
