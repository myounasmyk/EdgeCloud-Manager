# Implementation notes

These notes describe the continuum redesign and the measurements stored in this repository. They are source material for the formal report. They are not the final FYP report.

The parameters used for this run were locked in `docs/EXPERIMENT_DESIGN.md` before the placement dataset was generated.

## What was built

EdgeCloud Manager is a two-node prototype:

- Edge service on port 8000: dashboard, feature collection, strategy selection, local execution and SQLite logging.
- Cloud worker on port 8001: token-protected metrics, probe download and payload execution.
- Placement classifiers: Decision Tree, Random Forest and Logistic Regression, trained on the regenerated dataset.
- Four operator-selected strategies: ML-based, rule-based, Cloud-only and Edge-only.
- Scripts that regenerate the dataset, retrain, plot exploratory charts and rerun the comparison.
- Real sample inputs for W1–W6, documented in `docs/DATASETS.md`.

The Edge node builds each workload payload once from a real sample or an operator upload. Cloud execution uploads those bytes. The Cloud worker does not regenerate the farm data from a seed.

## Modules

| Module | Role |
| --- | --- |
| `backend/config.py` | Paths, ports, feature columns, rule thresholds and `EDGE_SLOWDOWN_FACTOR` |
| `backend/auth.py` | Bearer-token checks and the dashboard session cookie |
| `backend/edge_app.py` | Edge FastAPI app, dashboard routes and control API |
| `backend/cloud_app.py` | Cloud worker: metrics, probe, execute and load |
| `backend/monitor.py` | Process or host CPU/RAM samples, including load-worker children |
| `backend/load.py` | CPU and RAM load inside each service, using worker processes |
| `backend/network.py` | Live HTTP probe plus the selected software preset |
| `backend/collector.py` | Feature snapshot taken before execution |
| `backend/workloads.py` | W1–W6 payload build and execution from real samples |
| `backend/datasets.py` | Sample catalog, previews and uploads |
| `backend/disease_model.py` | ONNX MobileNetV3-Small inference for W4 |
| `backend/executor.py` | Edge and Cloud timing, upload, and the labelling rule |
| `backend/placement.py` | Four strategies and Cloud fallback |
| `backend/controller.py` | Selected strategy and confirmation state |
| `backend/db.py` | SQLite measurements, workloads, decisions and experiments |
| `ml/features.py` | Feature-vector construction |
| `ml/train.py` | Training, hold-out metrics and the single-class refusal |
| `ml/inference.py` | Load the selected model and predict |
| `ml/explain.py` | Decision-specific explanation text |
| `frontend/` | Dashboard, dataset browser and experiment charts |

## API

Edge, public:

- `GET /health`
- `GET /` dashboard

Edge, session or bearer token:

- `GET /api/session`, `POST /api/login`, `POST /api/logout`
- `GET /api/meta`, `GET /api/status`, `GET /api/history`, `GET /api/experiments`
- `POST /api/strategy`, `POST /api/network`, `POST /api/load`
- `POST /api/features`, `POST /api/decide`, `POST /api/benchmark`, `POST /api/workloads`
- `POST /api/decisions/{decision_id}/confirm`
- `GET /api/datasets`, `GET /api/samples`, `GET /api/samples/{sample_id}/preview`
- `POST /api/uploads`, `GET /api/uploads/{upload_id}/preview`, `POST /api/replay`
- `GET /api/ml/metrics`

Cloud, bearer token except health:

- `GET /health`
- `GET /metrics`, `GET /probe/bytes`, `POST /execute`, `POST /load`

## Design choices

- Strategy selection stays with the operator. Confirmation and override are available on the dashboard.
- `NODE_METRICS=process` is used when both services share one computer, so Edge load is not reported as Cloud load.
- `NODE_METRICS=host` is the two-machine setting.
- `NETWORK_MODE=software` measures the real HTTP path, then adds the selected continuum preset.
- `NETWORK_MODE=measured` reports only the live probe.
- The local demo sets `EDGE_SLOWDOWN_FACTOR=3.803030303030303`. Edge execution repeats the real workload until processing time reaches that multiple of the first pass. Cloud execution runs once. This is emulation of the published Raspberry Pi 4 versus workstation gap. A two-machine run sets the factor to 1 and remeasures.
- The API token is read from `.env`. Source code has no default secret.
- Local services bind to `127.0.0.1`. A two-machine deployment sets public bind addresses explicitly.
- Dashboard control APIs require a login session or the bearer token. A loopback demo can sign in automatically.
- W4 reuses `imaflower/plantvillage-mobilenetv3`. No new deep model was trained.
- Training refuses a labelled CSV that does not contain both EDGE and CLOUD.

## Preprocessing

Workload inputs:

- W1 and W2 send a compact JSON window of real sensor rows. Small, medium and large windows are 40/180/600 weather readings and 30/150/500 moisture readings.
- W3 sends a stored ZIP of 4, 8 or 16 PlantVillage leaves. Processing applies a median filter and measures greenness and brown-pixel ratio on each leaf.
- W4 sends a stored ZIP of 2, 4 or 8 leaves. Each leaf is converted to RGB, resized so the shortest edge is 256, centre-cropped to 224, scaled to 0–1 and normalised with ImageNet mean and standard deviation.
- W5 small sends 400 paddy rows as compact JSON. Medium and large send a stored ZIP of the full 2,789-row paddy table and the soil lab CSV. Large also adds growth-stage summaries.
- W6 small sends one 640×640 UAV tile. Medium stitches a 2×2 mosaic of 4 real tiles. Large stitches all 12 shipped tiles. The public MaizeMask release is tiled, so these mosaics are assembled from real tiles.

Placement features are collected before the dual execution. Disconnected latency is stored as 9999. Only Logistic Regression scales features, inside its pipeline.

## Dataset generation

`scripts/generate_dataset.py` calls the running Edge service. For every combination of 3 load profiles, 6 network presets, 6 workload types, 3 size classes and 1 repeat, `/api/benchmark` executes the same real-sample payload on Edge and Cloud.

The saved dataset has **324** rows: **233 EDGE** and **91 CLOUD**.

| Slice | EDGE | CLOUD |
| --- | ---: | ---: |
| idle | 82 | 26 |
| edge_busy | 73 | 35 |
| cloud_busy | 78 | 30 |
| normal / broadband | 26 | 28 |
| fiveg | 30 | 24 |
| fourg | 35 | 19 |
| rural | 36 | 18 |
| poor | 52 | 2 |
| disconnected | 54 | 0 |
| W1 | 54 | 0 |
| W2 | 54 | 0 |
| W3 | 17 | 37 |
| W4 | 41 | 13 |
| W5 | 50 | 4 |
| W6 | 17 | 37 |

Mean processing time was 783.2 ms on Edge and 151.1 ms on Cloud. Mean completion time was 783.2 ms on Edge and 674.0 ms on Cloud. Cloud CPU ranged from 0.0% to 89.82%. Under the Cloud-busy profile, Cloud CPU median was 78.4% and the maximum was 89.82%. Edge completion missed no dataset deadline. Cloud completion missed 15 deadlines, all on the poor preset for W1 and W2.

Feature ranges recorded during training:

| Feature | Min | Max |
| --- | ---: | ---: |
| edge_cpu | 0.0 | 100.0 |
| edge_ram | 21.21 | 44.94 |
| cloud_cpu | 0.0 | 89.82 |
| cloud_ram | 3.24 | 12.36 |
| latency_ms | 21.3 | 9999.0 |
| bandwidth_mbps | 0.0 | 22.6 |
| workload_size_kb | 5.45 | 1168.54 |
| deadline_ms | 250.0 | 15000.0 |

Exploratory plots:

- `data/results/eda_class_balance.png`
- `data/results/eda_feature_distributions.png`

## Labelling rule

1. Cloud unreachable or failed → EDGE.
2. Only one location meets the deadline → that location.
3. Otherwise the lower completion time wins.
4. If the times differ by less than 5%, EDGE wins.

## Models, hyperparameters and hold-out evaluation

Training uses a stratified 80/20 hold-out: 259 training rows and 65 test rows. `RANDOM_SEED` is 42. The positive class is CLOUD. Model selection uses mean 5-fold stratified CV F1 on the full labelled set.

| Model | Hyperparameters |
| --- | --- |
| Decision Tree | `max_depth=6`, `min_samples_leaf=6`, `class_weight=balanced` |
| Random Forest | `n_estimators=120`, `max_depth=8`, `min_samples_leaf=4`, `class_weight=balanced`, `n_jobs=1` |
| Logistic Regression | `StandardScaler` then `LogisticRegression(max_iter=500, class_weight=balanced)` |

| Model | Accuracy | Precision | Recall | F1 | CV F1 | Hold-out confusion matrix |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Decision Tree | 0.9385 | 0.8889 | 0.8889 | 0.8889 | 0.8202 | [[45, 2], [2, 16]] |
| Random Forest | 0.9231 | 0.8421 | 0.8889 | 0.8649 | 0.8353 | [[44, 3], [2, 16]] |
| Logistic Regression | 0.7846 | 0.5833 | 0.7778 | 0.6667 | 0.6041 | [[37, 10], [4, 14]] |

Selected model: **Random Forest**, by highest mean 5-fold CV F1.

Hold-out accuracy is not 100%. The earlier single-class run reported 100% because every row was EDGE. That figure is not comparable with this run.

Plots:

- `data/results/decision_tree_confusion.png`, `data/results/decision_tree_importance.png`
- `data/results/random_forest_confusion.png`, `data/results/random_forest_importance.png`
- `data/results/logistic_regression_confusion.png`, `data/results/logistic_regression_importance.png`

Random Forest importance was led by latency, workload type and deadline. Decision Tree importance used latency, deadline, workload type and size only.

## Disease-model evaluation

`python scripts/evaluate_disease_model.py` ran the reused ONNX model on two samples.

- PlantVillage listing slice, 120 images: **120 / 120**, accuracy **1.0**. The reused model was trained on PlantVillage, so this score can overlap the training distribution. It is not a field-photo result.
- PlantDoc official test images mapped onto 12 of the model classes, 102 images: **29 / 102**, accuracy **0.2843**. Potato healthy, spider mites and target spot have no PlantDoc test folder and were omitted.

The primary disease-model figure for this revision is the PlantDoc result.

## Explanations

- Decision Tree: the path taken by that sample.
- Random Forest: the vote count and the features most often used on those tree paths.
- Logistic Regression: the signed feature contributions for that sample.
- Rule-based strategy: the threshold that fired.

## Experiment setup

Machine recorded in `data/results/machine.json`:

- Host: Linux evaluation VM, 4 CPUs, 16003.3 MB RAM, Python 3.12.3
- Edge and Cloud ran as two local processes
- `NETWORK_MODE=software`
- `NODE_METRICS=process`
- Edge CPU affinity: core 0
- `EDGE_SLOWDOWN_FACTOR=3.803030303030303`
- recorded at 2026-12-29T15:25:33Z

Six scenarios were run with 3 repeats:

- A normal, broadband preset
- B Edge overloaded
- C Cloud overloaded, Cloud CPU target 85%
- D poor rural network
- E disconnected
- F mixed dynamic, 4G preset

For each workload, ground truth was measured by executing the same seed on Edge and Cloud immediately before the four strategies ran. Strategy order was shuffled. Decision accuracy compares the recommendation with that measured label. The strategies, deadlines and network presets were not adjusted after seeing the results.

Each strategy has 75 measured placements.

## Experiment results

| Strategy | Runs | Completion ms | Processing ms | Transfer bytes | Deadline rate | Edge CPU | Cloud CPU | Decision accuracy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ML-based | 75 | 437.091 | 396.076 | 136149.040 | 1.00 | 62.025 | 17.843 | 0.800 |
| Rule-based | 75 | 620.470 | 230.451 | 206907.640 | 1.00 | 65.172 | 18.249 | 0.707 |
| Edge-only | 75 | 770.590 | 770.590 | 0.000 | 1.00 | 65.073 | 18.877 | 0.680 |
| Cloud-only | 75 | 875.139 | 146.375 | 253694.613 | 0.96 | 64.255 | 18.074 | 0.440 |

In this run ML-based had the lowest average completion time and the highest decision accuracy. That is the measured result. The design was not changed afterwards to produce it.

Deadline rate was 1.00 for ML-based, rule-based and Edge-only. Cloud-only missed 3 deadlines, all high-urgency W2 jobs on the poor preset, with Cloud completion about 473 ms against the 250 ms deadline. The other three strategies kept those jobs on the Edge.

## Per-scenario analysis

Ground truth counts below are the 75 dual-execution labels, one per strategy placement group.

| Scenario | CLOUD labels | EDGE labels | What the run showed |
| --- | ---: | ---: | --- |
| A normal | 3 | 9 | ML-based completion 110.7 ms, accuracy 0.750. Cloud-only accuracy 0.250 because several light jobs were faster on Edge. |
| B Edge overloaded | 9 | 3 | Edge-only completion 1615.1 ms. ML-based, rule-based and Cloud-only stayed near 280 ms and accuracy 0.750. |
| C Cloud overloaded | 6 | 6 | All four strategies had accuracy near 0.50. Measured Cloud CPU median was 72.4% and maximum 81.6%. Only 4 of 48 samples were at or above 80%. |
| D poor network | 0 | 12 | Every measured winner was EDGE. ML-based and Edge-only accuracy 1.000. Cloud-only accuracy 0.000, completion 4519.7 ms, deadline rate 0.75. |
| E disconnected | 0 | 9 | Every strategy ran on Edge. Accuracy 1.000 for all four. |
| F mixed 4G | 6 | 12 | ML-based completion 183.5 ms and accuracy 0.833, the highest accuracy in that scenario. |

Scenario C needs a plain reading. The load target was 85%, and a check before dataset generation measured Cloud CPU at 80.85%. During the later experiment, Cloud CPU often sat below the 80% rule threshold while workloads were running. The overload condition was present in the labelled dataset more clearly than in every experiment sample. The 80% rule was not changed after that observation.

## What was measured and what was emulated

Measured:

- process CPU and RAM
- HTTP round-trip time and probe bandwidth
- payload upload and response size
- Edge and Cloud processing time
- end-to-end completion time
- disease-model accuracy on the PlantVillage slice and the PlantDoc test images

Published figures used as locked emulation inputs:

- FCC 24-136 broadband, 5G and 4G latency and upload figures
- NUWiNS Hawaii AT&T rural RTT and uplink percentiles
- Tarek et al. MobileNetV3 Small times, 251 ms on Raspberry Pi 4 and 66 ms on the workstation

Emulated on this single VM:

- the extra delay and upload wait after the real HTTP transfer
- the Edge slowdown factor
- CPU and RAM contention created by load workers inside each service
- the disconnected scenario

Not used as project measurements:

- the disease model card accuracy

## Limitations

- The saved numbers come from one VM, not from a Raspberry Pi and a separate Cloud VM.
- The Edge slowdown repeats real work. It does not reproduce every Raspberry Pi timing effect.
- Packet loss is not replayed from the Hawaii trace.
- Ground truth is measured just before the four strategy runs, so the later runs see a slightly warmed system.
- The PlantVillage 120/120 score can overlap the reused model's training distribution. The PlantDoc score is the harder field-image result, and it is low.
- W6 reports vegetation on a mosaic of published tiles. It is not a trained weed detector, and full survey frames were not published.
- Models must be retrained after a hardware or configuration change.

## Reproduction

```bash
python scripts/reproduce.py
```
