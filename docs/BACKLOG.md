# Iteration and backlog breakdown

The project follows the proposal timeline. Each iteration ends with a demonstrable increment.

## Iteration 1 — Foundation, communication and monitoring

- Repository layout, README and local start script
- Edge `/health` and `/metrics`
- Cloud `/health` and `/metrics`
- Bearer-token checks on service endpoints
- Dashboard gauges for CPU and RAM
- A trivial workload executed on either node

**Done when:** both services stay up, metrics refresh, and a workload can run on Edge or Cloud.

## Iteration 2 — Workloads, dataset and core placement

- Workload generator for W1–W6
- Feature collection for CPU, RAM, latency, bandwidth, connectivity and workload fields
- Labelled CSV from dual execution
- Training and hold-out metrics for the three classifiers
- Four placement strategies
- Dashboard recommendations and explanations

**Done when:** a closed loop runs from workload to recommendation, execution, logging and dashboard display.

## Iteration 3 — Adaptive dashboard and baselines

- Human confirmation and override
- Rule-based baseline
- Comparison of four recommendations on the same live features
- Experiment charts on the dashboard

## Iteration 4 — Measurement, security and experiments

- Real payload upload to the Cloud worker
- Software network scenarios and a measured two-machine mode
- Token login, localhost defaults and `.env.example`
- Repeated four-strategy experiments with tables and graphs
- Unit, API and integration tests
- SRS, use cases, diagrams, test results and traceability

## Product backlog

| ID | Story | Iteration |
| --- | --- | --- |
| B1 | As an operator, I can see Edge and Cloud CPU/RAM. | 1 |
| B2 | As an operator, I can see latency, bandwidth and connectivity. | 1 |
| B3 | As a developer, I can start Edge and Cloud locally or on two machines. | 1 |
| B4 | As an operator, I can generate W1–W6 workloads. | 2 |
| B5 | As a developer, I can build a labelled dataset from measured runs. | 2 |
| B6 | As a developer, I can train and compare three classifiers. | 2 |
| B7 | As an operator, I can select one of four strategies. | 2 |
| B8 | As an operator, I can read an explanation for the latest decision. | 2 |
| B9 | As an operator, I can confirm or override a recommendation. | 3 |
| B10 | As an operator, I can compare four strategies without executing. | 3 |
| B11 | As an examiner, I can see experiment charts for the four strategies. | 4 |
| B12 | As a developer, I can regenerate results with one command. | 4 |
| B13 | As an operator, I must authenticate before using control APIs. | 4 |
