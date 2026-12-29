# Software Requirements Specification

Product: EdgeCloud Manager  
Project: AI-Based Adaptive Workload Placement in a Cloud–Edge Continuum for Smart Agriculture  
Developers: Sajid Hussain, Muhammad Salman, Younas Khan

This SRS records the requirements implemented by the prototype. The approved proposal is the scope authority.

## 1. Purpose

EdgeCloud Manager recommends whether a smart-agriculture workload should run on one Edge node or one Cloud worker. The recommendation uses live CPU, RAM, latency, bandwidth, connectivity and workload features. A supervised classifier is decision support. The operator selects the strategy and may confirm or override a decision.

## 2. Functional requirements

| ID | Requirement |
| --- | --- |
| FR-01 | The system shall run one Edge service and one Cloud worker that communicate over HTTP. |
| FR-02 | The Edge service shall monitor Edge CPU and RAM, and shall read Cloud CPU and RAM from the Cloud worker. |
| FR-03 | The Edge service shall measure latency, bandwidth and connectivity toward the Cloud worker. |
| FR-04 | The operator shall be able to apply controllable network scenarios: good broadband, 5G, 4G, rural cellular, poor rural link, high latency, low bandwidth and disconnected. |
| FR-05 | The workload generator shall build W1–W6 from shipped real samples: FarmKit weather, FarmKit soil moisture and pump readings, PlantVillage leaf images, the UCI paddy table and MaizeMask UAV tiles. |
| FR-05a | The dashboard shall list those datasets, preview a chosen image sample, accept an operator CSV or image upload, and replay a short stream of real records. |
| FR-05b | W4 shall classify leaf images with the reused pretrained ONNX model and shall report the class and confidence. The project shall record accuracy on a PlantVillage slice and on a harder PlantDoc field-image set, and shall state the likely PlantVillage training overlap. |
| FR-06 | Each workload shall have a size class, urgency and deadline. |
| FR-07 | The Edge node shall build the workload payload once and shall upload those bytes when the Cloud executes the task. |
| FR-08 | The system shall support four human-selectable strategies: ML-based, rule-based, Cloud-only and Edge-only. |
| FR-09 | The ML strategy shall use a trained Decision Tree, Random Forest or Logistic Regression model. |
| FR-10 | Every recommendation shall include the chosen location and a short explanation of that decision. |
| FR-11 | The operator shall be able to request a recommendation without execution, and shall be able to require confirmation before dispatch. |
| FR-12 | The operator shall be able to override a pending recommendation to EDGE or CLOUD. |
| FR-13 | If the Cloud is unreachable, Cloud-bound strategies shall fall back to Edge execution. |
| FR-14 | The dashboard shall show live node metrics, network state, the latest recommendation, decision history and experiment charts. |
| FR-15 | The system shall store measurements, workloads, decisions, executions and experiment rows in SQLite, and shall export datasets and results as CSV. |
| FR-16 | A dataset script shall label each row by executing the same workload on Edge and Cloud and recording the measured winner. |
| FR-17 | Training shall report accuracy, precision, recall, F1 and a confusion matrix for each classifier on a held-out split. Training shall refuse a labelled dataset that does not contain both EDGE and CLOUD. |
| FR-18 | An experiment script shall compare the four strategies on completion time, processing time, data transfer, resource utilisation and decision accuracy. |
| FR-19 | Edge–Cloud service calls shall require a bearer token supplied from configuration, not from source code. |
| FR-20 | Dashboard control APIs shall require a login session or the same bearer token. |

## 3. Non-functional requirements

| ID | Requirement |
| --- | --- |
| NFR-01 | The implementation shall use Python, FastAPI, scikit-learn, SQLite/CSV, HTML, CSS, JavaScript and Chart.js. |
| NFR-02 | The prototype shall stay within one Edge node and one Cloud node. |
| NFR-03 | Placement shall not be fully autonomous. Strategy selection remains under operator control. |
| NFR-04 | The dashboard shall remain usable on a mobile-width browser. |
| NFR-05 | Local demos shall bind to localhost by default. A two-machine deployment may bind publicly only after the token and host settings are changed. |
| NFR-06 | Secrets shall not be committed. `.env` is local; `.env.example` contains no real token. |
| NFR-07 | A student shall be able to regenerate the dataset, retrain and rerun experiments with one command. |
| NFR-08 | Result files shall distinguish measured values from emulated network conditions and from the local Edge slowdown. |
| NFR-09 | Explanations shall be specific to the decision that was made. |
| NFR-10 | Unit, API and integration tests shall cover placement, authentication and a live Edge–Cloud transfer. |

## 4. Out of scope

Multi-cloud orchestration, Kubernetes, federated learning, deep or reinforcement learning, production-scale deployment, autonomous machinery, new crop-disease model development, and placement without a human-selectable strategy.

## 5. Rule-based baseline

1. If the Cloud is unreachable, choose EDGE.
2. If the workload is at most 80 KB and the deadline is at most 500 ms, choose EDGE.
3. If the workload is at least 180 KB, latency is at most 80 ms and Cloud CPU is below 80%, choose CLOUD.
4. If Edge CPU is at least 70% and Cloud CPU is below 80%, choose CLOUD.
5. Otherwise choose EDGE.

These thresholds were fixed in `docs/EXPERIMENT_DESIGN.md` before the placement rerun.

## 6. Labelling rule

The measured label is EDGE if the Cloud is unreachable or fails. If only one location meets the deadline, that location is the label. Otherwise the lower completion time wins. If the two times differ by less than 5%, the label is EDGE because local execution avoids sending the farm payload.
