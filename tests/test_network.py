from backend.network import PRESETS, transfer_seconds


def test_transfer_seconds_matches_bandwidth_formula():
    # 125000 bytes = 1 megabit, so 1 Mbps takes 1 second.
    assert abs(transfer_seconds(125000, 1.0) - 1.0) < 1e-9


def test_presets_cover_the_proposal_network_conditions():
    assert set(PRESETS) >= {"normal", "fiveg", "fourg", "rural", "poor", "high_latency", "low_bandwidth", "disconnected"}
    assert PRESETS["disconnected"]["connected"] is False
    assert PRESETS["poor"]["latency_ms"] > PRESETS["rural"]["latency_ms"] > PRESETS["normal"]["latency_ms"]
    assert PRESETS["normal"]["bandwidth_mbps"] > PRESETS["poor"]["bandwidth_mbps"]
    assert PRESETS["fourg"]["latency_ms"] > PRESETS["fiveg"]["latency_ms"]
