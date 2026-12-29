# Experiment design for the Cloud–Edge continuum

These parameters were chosen from the sources below **before** the placement dataset, training run and strategy comparison in this revision. They are not adjusted afterwards to favour one strategy.

The earlier real-data run labelled all 720 rows EDGE. That happened because Edge and Cloud ran at the same native speed, every connected preset was a slow rural link, and the heavy workloads were single small images. This design restores the proposal premise: a resource-limited Edge, a stronger Cloud, and a link that ranges from good broadband to disconnected.

## Compute gap

Source: Tarek, Aly, Eisa and Abul-Soud, "Optimized Deep Learning Algorithms for Tomato Leaf Disease Detection with Hardware Deployment", Electronics 2022, 11(1), 140. DOI 10.3390/electronics11010140.

The paper reports MobileNetV3 Small prediction time of 66 ms on its workstation and 251 ms on a Raspberry Pi 4 Model B.

Locked Edge slowdown for the single-computer demo:

```text
EDGE_SLOWDOWN_FACTOR = 251 / 66 = 3.803030...
```

The Edge process runs the real workload, then repeats that same work until Edge processing time reaches `EDGE_SLOWDOWN_FACTOR` times the first-pass time. The Cloud worker runs the workload once at the native speed of the evaluation machine. This is emulation. The evaluation VM is neither the paper's workstation nor a Raspberry Pi. The factor only imposes the published relative gap. A two-machine run on a real farm device sets `EDGE_SLOWDOWN_FACTOR=1` and remeasures.

`EDGE_CPU_AFFINITY=0` keeps the local Edge process on one core.

## Network scenarios

Cloud execution uploads the farm payload, so connected presets use an upload bandwidth, not a download bandwidth.

| Preset | Latency | Upload bandwidth | Basis |
| --- | --- | --- | --- |
| `normal` | 20.6 ms | 20.0 Mbps | Good broadband. FCC Communications Marketplace Report, FCC 24-136: United States 2023 mean fixed-broadband latency 20.6 ms (Opensignal). FCC deployment summary: median upstream speed of residential fixed connections, 20 Mbps. |
| `fiveg` | 32.6 ms | 22.6 Mbps | FCC 24-136: United States 2023 5G-NR mean latency 32.6 ms and mean upload speed 22.6 Mbps (Opensignal). |
| `fourg` | 45.3 ms | 8.8 Mbps | FCC 24-136: United States 2023 4G LTE mean latency 45.3 ms and mean upload speed 8.8 Mbps (Opensignal). |
| `rural` | 126.0 ms | 8.389 Mbps | NUWiNS Hawaii road test, August 2024, AT&T rural rows. RTT median 126.0 ms. Positive TCP uplink median 8.389 Mbps. CC BY 4.0. |
| `poor` | 423.0 ms | 1.049 Mbps | Same rural trace. RTT 90th percentile 423.0 ms. Positive uplink 10th percentile 1.049 Mbps. |
| `high_latency` | 423.0 ms | 8.389 Mbps | Rural RTT 90th percentile with the rural uplink median. |
| `low_bandwidth` | 126.0 ms | 1.049 Mbps | Rural RTT median with the rural uplink 10th percentile. |
| `disconnected` | — | — | Operator scenario. Not a trace percentile. |

`NETWORK_MODE=software` still measures the local HTTP path, then adds the preset latency and any missing upload wait. Packet loss is not replayed. The Hawaii urban rows were inspected and not used as the good cellular case: AT&T urban RTT median on that road test was 113 ms, which the source paper already describes as high relative to the mainland.

## Workload sizes

Light sensor jobs stay light. Compute-heavy jobs use batches, the full analytics table, or a mosaic of real UAV tiles.

| Workload | Small | Medium | Large |
| --- | --- | --- | --- |
| W1 weather summary | 40 readings | 180 readings | 600 readings |
| W2 soil moisture | 30 readings | 150 readings | 500 readings |
| W3 leaf processing | 4 PlantVillage leaves | 8 leaves | 16 leaves |
| W4 disease classification | 2 leaves | 4 leaves | 8 leaves |
| W5 farm analytics | 400 paddy rows | full 2,789-row table | full table, plus growth-stage irrigation and rainfall summaries |
| W6 UAV processing | one 640×640 tile | 2×2 mosaic of 4 real tiles | mosaic of all 12 shipped tiles |

The public MaizeMask release is tiled. Full survey frames were not published, so W6 medium and large stitch the shipped real tiles into a mosaic and record that limitation.

## Deadlines

High-urgency soil-moisture work uses 250 ms. That is the real-time irrigation-control window reported for a 100 ms valve response plus a 50 ms margin by Abdulghani, "Hybrid LSTM-edge correction architecture for physics-informed crop health monitoring in distributed agricultural robotics", Frontiers in Agronomy, 2026, DOI 10.3389/fagro.2026.1764002.

The other deadlines are operator limits for this prototype, set before the run so that a slow rural upload or a busy node can miss them:

| Workload | High | Medium | Low |
| --- | --- | --- | --- |
| W1 | 500 ms | 1500 ms | 3000 ms |
| W2 | 250 ms | 800 ms | 2000 ms |
| W3 | 2000 ms | 4000 ms | 8000 ms |
| W4 | 2000 ms | 4000 ms | 8000 ms |
| W5 | 3000 ms | 6000 ms | 12000 ms |
| W6 | 4000 ms | 8000 ms | 15000 ms |

## Rule-based baseline

The baseline stays a fixed rule, not a fitted model:

1. If the Cloud is unreachable, choose EDGE.
2. If the workload is at most 80 KB and the deadline is at most 500 ms, choose EDGE.
3. If the workload is at least 180 KB, latency is at most 80 ms and Cloud CPU is below 80%, choose CLOUD.
4. If Edge CPU is at least 70% and Cloud CPU is below 80%, choose CLOUD.
5. Otherwise choose EDGE.

The 80 ms latency limit sits above the broadband, 5G and 4G presets and below the rural median of 126 ms. The 80 KB and 180 KB size limits separate the light sensor payloads from the image batches. These thresholds were fixed with the presets. They were not tuned after the strategy comparison.

## Load, dataset and comparison

Cloud CPU load uses worker processes, because Python threads in one process did not raise measured Cloud CPU above about 31% on the previous run. The Cloud-overloaded profile targets 85% CPU, above the 80% rule threshold. On this evaluation VM, four busy workers reached about 68% host CPU, so a target of 80% or more starts two extra workers. A check before the dataset run measured Cloud CPU at 80.85% under that profile, and Edge CPU at 9.0%.

The labelled dataset uses 3 load profiles (idle, Edge busy, Cloud busy), 6 network presets (`normal`, `fiveg`, `fourg`, `rural`, `poor`, `disconnected`), 6 workloads, 3 size classes and 1 repeat: 324 rows. The four-strategy comparison keeps scenarios A–F and 3 repeats. Scenario A uses broadband, scenario D uses the poor rural preset, and scenario F uses 4G.

Training refuses a dataset that does not contain both EDGE and CLOUD labels.

## What this design does not do

It does not change labels by hand. It does not choose the slowdown, the presets or the rule thresholds after seeing which strategy wins. The comparison reports the measured result, including a result in which a baseline beats the classifier.
