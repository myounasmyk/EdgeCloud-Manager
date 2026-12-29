# Traceability

| Proposal objective | Implementation | Evidence |
| --- | --- | --- |
| 1. Set up one Edge node and one Cloud VM with controllable network conditions | `backend/edge_app.py`, `backend/cloud_app.py`, `backend/network.py`, `scripts/emulate_network.py`, `scripts/emulate_network_linux.sh`, README two-machine section | `/health` on both services; network presets; two-machine notes |
| 2. Monitor CPU, RAM, latency, bandwidth and connectivity, and generate agricultural workloads | `backend/monitor.py`, `backend/collector.py`, `backend/workloads.py`, `backend/datasets.py`, `scripts/generate_workload.py` | Dashboard gauges; W1–W6 payloads built from `data/samples/`; feature vector |
| 3. Generate a labelled dataset and train/evaluate Decision Tree, Random Forest and Logistic Regression | `scripts/generate_dataset.py`, `ml/train.py`, `ml/models/`, `data/results/model_metrics.json`, `docs/EXPERIMENT_DESIGN.md` | 324 labelled rows with both classes; hold-out metrics; confusion-matrix and feature-importance PNGs; EDA plots |
| 4. Implement ML, rule-based, Cloud-only and Edge-only placement, plus a dashboard with explanations, history and charts | `backend/placement.py`, `backend/controller.py`, `ml/explain.py`, `frontend/` | Strategy cards, confirmation, history table, comparison charts |
| 5. Compare the four strategies on latency, processing time, data transfer, resource utilisation and decision accuracy | `scripts/run_experiments.py`, `scripts/plot_results.py`, `data/results/` | `strategy_comparison_overall.csv`, scenario table and PNG graphs |

| Proposal deliverable | Location |
| --- | --- |
| Working prototype | `backend/`, `frontend/`, `ml/` |
| REST APIs, SQLite/CSV, dataset and training scripts | `backend/edge_app.py`, `backend/cloud_app.py`, `backend/db.py`, `scripts/` |
| Labelled dataset and model reports | `data/datasets/placement_dataset.csv`, `data/results/model_metrics.json` |
| Four-strategy comparison tables and graphs | `data/results/strategy_comparison*.csv`, `data/results/strategy_*.png` |
| Dashboard | `frontend/`, served at the Edge service |
| SRS, diagrams, test plan and results | `docs/` |

| Mid-term requirement | Implementation |
| --- | --- |
| Token-protected Edge–Cloud REST calls | `backend/auth.py` |
| No secrets in source | `.env.example`, token loaded from environment |
| Human-selectable strategies | Dashboard strategy cards and `/api/strategy` |
| Explainable recommendation | `ml/explain.py` |
| SQLite schema for measurements, workloads, decisions and experiments | `backend/db.py`, `docs/diagrams/database.png` |
