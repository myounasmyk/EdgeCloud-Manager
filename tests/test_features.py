from backend.workloads import build_workload_spec
from ml.features import FEATURE_COLUMNS, build_feature_vector, features_to_frame


def test_feature_vector_contains_required_columns():
    spec = build_workload_spec("W6", "large", "low", seed=3)
    features = build_feature_vector(
        {"cpu": 40, "ram": 50, "cpu_avg": 38, "ram_avg": 49},
        {"cpu": 20, "ram": 33, "cpu_avg": 19, "ram_avg": 32},
        {"latency_ms": 120, "bandwidth_mbps": 4, "connectivity": 1},
        spec,
    )
    assert set(FEATURE_COLUMNS).issubset(features)
    frame = features_to_frame([features])
    assert list(frame.columns) == FEATURE_COLUMNS
    assert frame.iloc[0]["workload_type_code"] == 6
    assert features["workload_size_kb"] == spec["size_kb"]


def test_disconnected_probe_uses_sentinel_latency():
    spec = build_workload_spec("W2", "small", "high", seed=4)
    features = build_feature_vector(
        {"cpu": 10, "ram": 20},
        {"cpu": 0, "ram": 0},
        {"latency_ms": None, "bandwidth_mbps": 0, "connectivity": 0},
        spec,
    )
    assert features["connectivity"] == 0
    assert features["latency_ms"] == 9999
