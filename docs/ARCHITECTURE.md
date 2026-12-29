# Architecture and design

## Overview

EdgeCloud Manager is a small two-node prototype. The Edge service hosts the dashboard, collects features, applies the operator-selected strategy and executes local workloads. The Cloud worker executes payloads that the Edge node uploads. SQLite stores operational history. CSV files store the labelled dataset and experiment tables.

## Layers

1. **Presentation.** `frontend/` is a single dashboard served by the Edge service. It uses Chart.js for live and experiment charts.
2. **Application services.** `backend/edge_app.py` exposes the control API. `backend/controller.py` applies the strategy. `ml/engine.py` returns the model recommendation and explanation. `backend/collector.py` builds the feature vector.
3. **Execution services.** `backend/edge_app.py` runs Edge workloads. `backend/cloud_app.py` receives the payload and runs the same workload code.
4. **Data.** `backend/db.py` owns the SQLite schema. Dataset and experiment scripts write CSV and PNG files under `data/`.

## Placement path

1. Build the workload payload and record its byte size.
2. Read Edge metrics, Cloud metrics and the network probe.
3. Ask the selected strategy for EDGE or CLOUD.
4. If confirmation is enabled, wait for the operator.
5. Execute locally, or upload the payload to the Cloud.
6. If Cloud execution fails, run the same payload on the Edge and record the fallback.

## Measurement modes

- `NODE_METRICS=process` measures each service process. Use this when both services share one computer.
- `NODE_METRICS=host` measures the whole machine. Use this when Edge and Cloud are separate computers.
- `NETWORK_MODE=software` measures the real HTTP path, then adds the selected continuum preset delay and upload cap.
- The local demo repeats Edge work to `EDGE_SLOWDOWN_FACTOR`. Cloud execution runs once. A two-machine run sets that factor to 1.
- `NETWORK_MODE=measured` reports only the live probe. Use this on two machines, or after Linux `tc`/`netem` has shaped the link.

## Security

The API token comes from `EDGECLOUD_API_TOKEN` in the environment or `.env`. Cloud `/metrics`, `/execute`, `/probe/bytes` and `/load` require `Authorization: Bearer`. Dashboard `/api/*` routes require that bearer token or a login session cookie. Local demos may auto-create a session for loopback browsers. Services bind to `127.0.0.1` unless the operator sets a public host for a two-machine deployment.

## Diagrams

PNG files are in `docs/diagrams/`. Graphviz sources for the architecture, flow, use-case and database diagrams are in `docs/diagrams/src/`. The sequence diagrams are UML diagrams with lifelines:

- architecture
- flow
- use case
- system sequence: `docs/diagrams/src/sequence_recommend_and_run.puml`
- dataset browse and replay: `docs/diagrams/src/sequence_browse_and_replay.puml`
- database

Workload payloads come from the shipped samples in `data/samples/`. See `docs/DATASETS.md`.
