# Test plan

This plan covers the Cloud–Edge continuum prototype after the redesign in `docs/EXPERIMENT_DESIGN.md`. Results from the matching run are in `docs/TEST_RESULTS.md`.

## Test levels

| Level | Scope | Environment | Entry |
| --- | --- | --- | --- |
| Unit | Workload payloads, labelling rule, features, network formula, rule baseline, single-class training guard | `pytest`, no live demo ports | Dependencies installed |
| API | Public health, token checks, login session, recommendation, Edge-only execution, dataset catalog and preview | FastAPI TestClient | `EDGECLOUD_API_TOKEN` set by the test fixture |
| Integration | Live Edge and Cloud processes, payload upload, confirmation hold | Temporary services on ports 18000 and 18001 | Same token available to the child processes |
| System / experiment | Four strategies under scenarios A–F, three repeats | Demo services on ports 8000 and 8001 | Trained model loaded; design parameters unchanged |
| Model evaluation | Placement hold-out metrics and disease-model accuracy | Offline scripts | Labelled CSV and evaluation images present |

Unit and API tests set `EDGE_SLOWDOWN_FACTOR=1` so they stay short. The saved dataset and experiments use the locked factor `3.803030303030303`.

## Techniques

- Equivalence partitioning for the four strategies, the connected presets and the disconnected fallback.
- Boundary checks for the labelling rule: Cloud down, deadline miss, and the 5% tie that prefers EDGE.
- Boundary checks for the rule baseline: unreachable Cloud, large payload on an acceptable link, and the documented size and latency limits.
- Negative authentication: missing token, wrong token, unauthenticated status request.
- A live transfer check that the Cloud worker reports the received byte count.
- A training refusal when the labelled CSV contains only one class.
- Held-out placement evaluation, separate from the later strategy experiment.
- Disease-model evaluation on a PlantVillage listing slice and on PlantDoc field photographs.
- Scenario testing for the experiment: broadband idle, Edge overload, Cloud overload, poor rural link, disconnected, and mixed 4G.

## Test-case table

| ID | Level | Technique | Requirement | Check |
| --- | --- | --- | --- | --- |
| TC-U01 | Unit | Equivalence | FR-05 | W1–W6 execute from shipped real samples |
| TC-U02 | Unit | Repeatability | FR-05 | The same seed rebuilds the same payload |
| TC-U03 | Unit | Interface | FR-07 | Public workload spec hides payload bytes and reports transfer size |
| TC-U04 | Unit | Equivalence | FR-05b | W4 uses the pretrained ONNX model and a batch of 2 leaves |
| TC-U05 | Unit | Equivalence | FR-05 | Large W3 uses 16 leaves, large W6 is wider than one tile, medium W5 uses all 2,789 paddy rows |
| TC-U06 | Unit | Equivalence | FR-05 | W1 summary uses station humidity from the weather CSV |
| TC-U07 | Unit | Boundary | FR-16 | Label is EDGE when the Cloud is down |
| TC-U08 | Unit | Boundary | FR-16 | Deadline miss and the 5% tie follow the labelling rule |
| TC-U09 | Unit | Equivalence | FR-03 | Transfer time matches the bandwidth formula |
| TC-U10 | Unit | Equivalence | FR-04 | Presets include broadband, 5G, 4G, rural, poor, high latency, low bandwidth and disconnected |
| TC-U11 | Unit | Equivalence | FR-08 | Rule baseline chooses EDGE when the Cloud is unreachable |
| TC-U12 | Unit | Boundary | FR-08 | Rule baseline offloads a large payload when latency and Cloud CPU are acceptable |
| TC-U13 | Unit | Equivalence | FR-13 | Cloud-only falls back to EDGE without connectivity |
| TC-U14 | Unit | Equivalence | FR-08 | Edge-only always returns EDGE |
| TC-U15 | Unit | Equivalence | NFR-09 | Rule explanation names the matched condition |
| TC-U16 | Unit | Negative | FR-17 | Training refuses a dataset that contains only EDGE labels |
| TC-U17 | Unit | Equivalence | FR-02 | Feature vector contains every required column |
| TC-U18 | Unit | Boundary | FR-03 | Disconnected probe stores the 9999 ms latency sentinel |
| TC-A01 | API | Equivalence | FR-01 | `/health` is public |
| TC-A02 | API | Negative | FR-20 | `/api/status` requires authentication |
| TC-A03 | API | Negative | FR-19 | Cloud metrics reject a missing or wrong token |
| TC-A04 | API | Equivalence | FR-20 | Login session can request a recommendation |
| TC-A05 | API | Equivalence | FR-08 | Strategy selection and Edge-only execution work |
| TC-A06 | API | Equivalence | FR-05a | Dataset catalog and sample preview respond |
| TC-I01 | Integration | Live transfer | FR-07 | Cloud receives the uploaded payload and Edge places the workload |
| TC-I02 | Integration | State | FR-11 | Confirmation holds execution until the operator confirms |
| TC-M01 | Model evaluation | Hold-out | FR-17 | Training writes accuracy, precision, recall, F1 and a confusion matrix for each classifier |
| TC-M02 | Model evaluation | Held-out images | FR-05b | Disease accuracy is measured on PlantVillage and on PlantDoc, with the overlap warning recorded |
| TC-E01 | Experiment | Scenario | FR-18 | Four strategies run on scenarios A–F for 3 repeats |
| TC-E02 | Experiment | Scenario | FR-04 | Scenario A uses broadband, D uses the poor rural preset, F uses 4G |
| TC-E03 | Experiment | Integrity | NFR-08 | Results are written from the run and are not edited afterwards |

## Entry and exit

Entry: dependencies installed, sample files present, and `EDGECLOUD_API_TOKEN` available.

Exit for the automated suite: all unit, API and integration tests pass.

Exit for the experiment: the comparison tables and graphs are written from an actual run. A baseline may beat the classifier. That outcome is recorded.

## Commands

```bash
python -m pytest -q
python scripts/evaluate_disease_model.py
python scripts/reproduce.py
```

The live integration tests start their own services. They do not depend on the demo ports.
