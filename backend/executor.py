"""Edge and Cloud execution with measured timing and real payload transfer."""

from __future__ import annotations

import json
import time
from typing import Any

from backend.auth import auth_headers
from backend.config import CLOUD_URL, EDGE_COMPUTE_PASSES, EDGE_SLOWDOWN_FACTOR
from backend.http_client import get_client
from backend.network import apply_software_link, load_profile
from backend.workloads import build_payload, execute_payload


def label_better_location(
    edge_run: dict[str, Any],
    cloud_run: dict[str, Any],
    connectivity: int,
    deadline_ms: float,
) -> str:
    """Choose the measured winner.

    1. If the Cloud is unreachable or failed, the label is EDGE.
    2. If only one location meets the deadline, that location wins.
    3. Otherwise the lower completion time wins.
    4. If the times differ by less than 5 percent, EDGE wins because it avoids
       sending farm data off the node.
    """
    if not connectivity or not cloud_run.get("success"):
        return "EDGE"
    edge_ok = bool(edge_run.get("success")) and float(edge_run["completion_ms"]) <= deadline_ms
    cloud_ok = bool(cloud_run.get("success")) and float(cloud_run["completion_ms"]) <= deadline_ms
    if edge_ok and not cloud_ok:
        return "EDGE"
    if cloud_ok and not edge_ok:
        return "CLOUD"
    if not edge_run.get("success"):
        return "CLOUD"
    edge_ms = float(edge_run["completion_ms"])
    cloud_ms = float(cloud_run["completion_ms"])
    if edge_ms <= cloud_ms * 1.05:
        return "EDGE"
    return "CLOUD"


def _payload_of(spec: dict[str, Any]) -> bytes:
    payload = spec.get("payload")
    if isinstance(payload, (bytes, bytearray)):
        return bytes(payload)
    return build_payload(spec["workload_type"], spec["size_class"], int(spec["payload_seed"]))


def execute_local(spec: dict[str, Any], location: str = "EDGE") -> dict[str, Any]:
    payload = _payload_of(spec)
    started = time.perf_counter()
    result = execute_payload(spec["workload_type"], payload, passes=1)
    first_pass_s = time.perf_counter() - started
    repeats = 1
    # Local demo only: repeat the real Edge work until the published Pi/workstation
    # ratio is reached. Cloud execution does not use this path.
    if location == "EDGE" and EDGE_SLOWDOWN_FACTOR > 1.0 and first_pass_s > 0:
        target_s = first_pass_s * EDGE_SLOWDOWN_FACTOR
        while (time.perf_counter() - started) < target_s:
            result = execute_payload(spec["workload_type"], payload, passes=1)
            repeats += 1
    elif location == "EDGE" and EDGE_COMPUTE_PASSES > 1:
        result = execute_payload(spec["workload_type"], payload, passes=EDGE_COMPUTE_PASSES)
        repeats = EDGE_COMPUTE_PASSES
    processing_ms = (time.perf_counter() - started) * 1000.0
    result["compute_passes"] = repeats
    result["edge_slowdown_factor"] = EDGE_SLOWDOWN_FACTOR if location == "EDGE" else 1.0
    return {
        "success": True,
        "location": location,
        "processing_ms": round(processing_ms, 3),
        "transfer_ms": 0.0,
        "completion_ms": round(processing_ms, 3),
        "data_transfer_bytes": 0,
        "payload_bytes": len(payload),
        "met_deadline": processing_ms <= float(spec["deadline_ms"]),
        "result": result,
        "error": None,
        "measurement": "local-wall-clock",
    }


def execute_on_cloud(spec: dict[str, Any], timeout: float | None = None) -> dict[str, Any]:
    profile = load_profile()
    payload = _payload_of(spec)
    transfer_bytes = len(payload)
    if not profile["connected"]:
        return {
            "success": False,
            "location": "CLOUD",
            "processing_ms": None,
            "transfer_ms": None,
            "completion_ms": None,
            "data_transfer_bytes": 0,
            "payload_bytes": transfer_bytes,
            "met_deadline": False,
            "result": {},
            "error": "Cloud unreachable",
            "measurement": "not-attempted",
        }

    bandwidth = float(profile.get("bandwidth_mbps") or 1.0)
    estimated_transfer_s = (transfer_bytes * 8) / max(bandwidth, 0.1) / 1_000_000
    timeout = timeout or max(20.0, estimated_transfer_s + float(profile.get("latency_ms") or 0) / 1000.0 + 15.0)

    started = time.perf_counter()
    transfer_started = time.perf_counter()
    try:
        client = get_client()
        response = client.post(
            f"{CLOUD_URL}/execute",
            headers=auth_headers(),
            data={
                "workload_id": spec["id"],
                "workload_type": spec["workload_type"],
                "size_class": spec["size_class"],
                "deadline_ms": str(spec["deadline_ms"]),
            },
            files={"payload": ("payload.bin", payload, "application/octet-stream")},
            timeout=timeout,
        )
        measured_transfer_s = time.perf_counter() - transfer_started
        response.raise_for_status()
        link = apply_software_link(transfer_bytes + len(response.content), measured_transfer_s, profile)
        body = response.json()
        completion_ms = (time.perf_counter() - started) * 1000.0
        processing_ms = float(body.get("processing_ms") or 0.0)
        response_bytes = len(response.content)
        return {
            "success": True,
            "location": "CLOUD",
            "processing_ms": round(processing_ms, 3),
            "transfer_ms": round(max(0.0, completion_ms - processing_ms), 3),
            "completion_ms": round(completion_ms, 3),
            "data_transfer_bytes": transfer_bytes + response_bytes,
            "payload_bytes": transfer_bytes,
            "met_deadline": completion_ms <= float(spec["deadline_ms"]),
            "result": body.get("result") or {},
            "error": None,
            "measurement": "http-wall-clock",
            "link": link,
            "cloud_received_bytes": body.get("received_bytes"),
        }
    except Exception as exc:  # noqa: BLE001
        completion_ms = (time.perf_counter() - started) * 1000.0
        return {
            "success": False,
            "location": "CLOUD",
            "processing_ms": None,
            "transfer_ms": round(completion_ms, 3),
            "completion_ms": round(completion_ms, 3),
            "data_transfer_bytes": transfer_bytes,
            "payload_bytes": transfer_bytes,
            "met_deadline": False,
            "result": {},
            "error": str(exc),
            "measurement": "http-wall-clock",
        }


def benchmark_both(spec: dict[str, Any], connectivity: int) -> dict[str, Any]:
    """Run the same payload on Edge and Cloud and label the measured winner."""
    edge_run = execute_local(spec, "EDGE")
    cloud_run = execute_on_cloud(spec) if connectivity else {
        "success": False,
        "location": "CLOUD",
        "processing_ms": None,
        "transfer_ms": None,
        "completion_ms": None,
        "data_transfer_bytes": 0,
        "met_deadline": False,
        "result": {},
        "error": "Cloud unreachable",
    }
    label = label_better_location(edge_run, cloud_run, connectivity, float(spec["deadline_ms"]))
    return {"edge": edge_run, "cloud": cloud_run, "label": label}
