# Test results

## Automated suite

Command:

```bash
python -m pytest -q
```

Result on 2026-12-29, after the continuum redesign:

```text
26 passed, 3 warnings in 6.55s
```

Result on 2026-12-29, after the farmer product and product-quality pass:

```text
47 passed
```

The later suite adds farmer accounts, private field access, sensor tokens, unit conversion, demo-account limits, launcher checks, and the leaf-photo gate.

Leaf-photo hold-out rates are in `docs/DATASETS.md` and `data/results/leaf_gate_eval.json`.

The warnings are the existing Starlette TestClient deprecation and the FastAPI `on_event` deprecation. They did not fail a test.

| ID | Test | Result |
| --- | --- | --- |
| TC-U01 | `test_workloads_w1_to_w6_execute_from_real_samples` | Pass |
| TC-U02 | `test_same_seed_rebuilds_the_same_payload` | Pass |
| TC-U03 | `test_public_spec_hides_payload_bytes` | Pass |
| TC-U04 | `test_disease_workload_uses_the_pretrained_model` | Pass |
| TC-U05 | `test_heavy_workloads_use_batches_and_the_full_table` | Pass |
| TC-U06 | `test_weather_summary_uses_station_readings` | Pass |
| TC-U07 | `test_label_prefers_edge_when_cloud_is_down` | Pass |
| TC-U08 | `test_label_uses_deadline_then_completion_time` | Pass |
| TC-U09 | `test_transfer_seconds_matches_bandwidth_formula` | Pass |
| TC-U10 | `test_presets_cover_the_proposal_network_conditions` | Pass |
| TC-U11 | `test_rule_based_prefers_edge_when_disconnected` | Pass |
| TC-U12 | `test_rule_based_offloads_large_work_when_link_is_acceptable` | Pass |
| TC-U13 | `test_cloud_only_falls_back_without_connectivity` | Pass |
| TC-U14 | `test_edge_only_always_edge` | Pass |
| TC-U15 | `test_rule_explanation_mentions_the_matched_condition` | Pass |
| TC-U16 | `test_training_refuses_a_single_class_dataset` | Pass |
| TC-U17 | `test_feature_vector_contains_required_columns` | Pass |
| TC-U18 | `test_disconnected_probe_uses_sentinel_latency` | Pass |
| TC-A01 | `test_health_is_public` | Pass |
| TC-A02 | `test_status_requires_authentication` | Pass |
| TC-A03 | `test_metrics_reject_missing_and_wrong_tokens` | Pass |
| TC-A04 | `test_login_and_decide_with_session` | Pass |
| TC-A05 | `test_strategy_selection_and_edge_only_execution` | Pass |
| TC-A06 | `test_dataset_catalog_and_sample_preview` | Pass |
| TC-I01 | `test_live_cloud_receives_payload_and_edge_places_workload` | Pass |
| TC-I02 | `test_confirmation_holds_execution_until_operator_confirms` | Pass |

The original 26 automated tests passed. After the farmer product work, 47 automated tests passed and 0 failed.

## Model evaluation

TC-M01 passed. Training used the 324-row dataset with 233 EDGE and 91 CLOUD labels. All three classifiers were fitted. Hold-out results are in `docs/IMPLEMENTATION_NOTES.md` and `data/results/model_metrics.json`.

TC-M02 passed as a measurement, not as an accuracy target.

| Sample | Images | Correct | Accuracy | Note |
| --- | ---: | ---: | ---: | --- |
| PlantVillage listing slice | 120 | 120 | 1.0000 | Likely overlaps the reused model's training distribution |
| PlantDoc mapped test images | 102 | 29 | 0.2843 | Field-condition photographs from a different dataset |

The primary disease-model figure for this revision is the PlantDoc result, 29 / 102.

## Experiment

TC-E01, TC-E02 and TC-E03 were run with `python scripts/run_experiments.py --clear --repeats 3`.

- 300 strategy placements were recorded: 75 per strategy.
- Scenario A used the broadband preset, scenario D used the poor rural preset, and scenario F used 4G.
- The tables in `data/results/strategy_comparison_overall.csv` and `data/results/strategy_comparison.csv` were written by that run.

Overall averages from that run:

| Strategy | Runs | Completion ms | Deadline rate | Decision accuracy |
| --- | ---: | ---: | ---: | ---: |
| ML-based | 75 | 437.091 | 1.00 | 0.800 |
| Rule-based | 75 | 620.470 | 1.00 | 0.707 |
| Edge-only | 75 | 770.590 | 1.00 | 0.680 |
| Cloud-only | 75 | 875.139 | 0.96 | 0.440 |

Cloud-only missed the deadline on 3 of its 12 poor-network placements. Those three were high-urgency W2 jobs whose Cloud completion was about 473 ms against a 250 ms deadline. ML-based, rule-based and Edge-only kept those jobs on the Edge and met the deadline.

Per-scenario analysis is in `docs/IMPLEMENTATION_NOTES.md`.
