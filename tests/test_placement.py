from backend.placement import recommend, rule_based
from backend.workloads import build_workload_spec
from ml.features import build_feature_vector


def _features(**overrides):
    spec = build_workload_spec("W2", "small", "high", seed=7)
    features = build_feature_vector(
        {"cpu": 22, "ram": 40, "cpu_avg": 20, "ram_avg": 39},
        {"cpu": 18, "ram": 30, "cpu_avg": 17, "ram_avg": 29},
        {"latency_ms": 30, "bandwidth_mbps": 25, "connectivity": 1},
        spec,
    )
    features.update(overrides)
    return features


def test_rule_based_prefers_edge_when_disconnected():
    location, explanation = rule_based(_features(connectivity=0))
    assert location == "EDGE"
    assert "EDGE" in explanation


def test_rule_based_offloads_large_work_when_link_is_acceptable():
    location, explanation = rule_based(
        _features(workload_size_kb=420, deadline_ms=3500, latency_ms=40, cloud_cpu=20, edge_cpu=30)
    )
    assert location == "CLOUD"
    assert "Rule-based" in explanation


def test_cloud_only_falls_back_without_connectivity():
    result = recommend("cloud_only", _features(connectivity=0))
    assert result["location"] == "EDGE"


def test_edge_only_always_edge():
    result = recommend("edge_only", _features(edge_cpu=90, connectivity=1))
    assert result["location"] == "EDGE"


def test_rule_explanation_mentions_the_matched_condition():
    _, explanation = rule_based(_features(connectivity=0))
    assert "connectivity" in explanation.lower()
