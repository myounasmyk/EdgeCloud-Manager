from backend.executor import label_better_location
from backend.workloads import build_payload, build_workload_spec, execute_payload, execute_workload, public_spec


def test_workloads_w1_to_w6_execute_from_real_samples():
    for workload_type in ("W1", "W2", "W3", "W4", "W5", "W6"):
        payload, sample = build_payload(workload_type, "small", 21)
        result = execute_payload(workload_type, payload)
        assert "task" in result
        assert sample["dataset_id"] != "synthetic"
        assert len(payload) > 20


def test_same_seed_rebuilds_the_same_payload():
    first, _ = build_payload("W6", "small", 99)
    second, _ = build_payload("W6", "small", 99)
    assert first == second


def test_public_spec_hides_payload_bytes():
    spec = build_workload_spec("W2", "small", "high", seed=7)
    visible = public_spec(spec)
    assert "payload" not in visible
    assert visible["transfer_bytes"] == len(spec["payload"])
    assert visible["dataset_id"] == "farmkit-soil-moisture"
    result = execute_workload("W2", 7, "small")
    assert result["samples"] > 0
    assert "m3m3" in result["alert_reason"] or result["mean_moisture_m3m3"] > 0


def test_disease_workload_uses_the_pretrained_model():
    result = execute_workload("W4", 4, "small")
    assert result["classifier"] == "imaflower/plantvillage-mobilenetv3"
    assert result["prediction"]
    assert result["batch_size"] == 2
    assert 0.0 <= result["confidence"] <= 1.0


def test_heavy_workloads_use_batches_and_the_full_table():
    leaves = execute_workload("W3", 5, "large")
    mosaic = execute_workload("W6", 5, "large")
    table = execute_workload("W5", 5, "medium")
    assert leaves["batch_size"] == 16
    assert mosaic["width"] > 640 and mosaic["height"] > 640
    assert table["rows"] == 2789
    assert table["full_table"] is True


def test_weather_summary_uses_station_readings():
    result = execute_workload("W1", 3, "small")
    assert result["samples"] >= 40
    assert result["mean_humidity_pct"] is not None


def test_label_prefers_edge_when_cloud_is_down():
    edge = {"success": True, "completion_ms": 40}
    cloud = {"success": False, "completion_ms": None}
    assert label_better_location(edge, cloud, 0, 150) == "EDGE"


def test_label_uses_deadline_then_completion_time():
    edge = {"success": True, "completion_ms": 400}
    cloud = {"success": True, "completion_ms": 120}
    assert label_better_location(edge, cloud, 1, 200) == "CLOUD"
    close_edge = {"success": True, "completion_ms": 100}
    close_cloud = {"success": True, "completion_ms": 103}
    assert label_better_location(close_edge, close_cloud, 1, 500) == "EDGE"
