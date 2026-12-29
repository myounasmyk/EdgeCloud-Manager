# Fully dressed use cases

## UC-01 Monitor Edge and Cloud status

- **Actor:** Operator
- **Preconditions:** Edge and Cloud services are running. The operator is signed in to the dashboard.
- **Trigger:** The dashboard opens or the refresh timer fires.
- **Main success path:**
  1. The dashboard requests `/api/status`.
  2. The Edge service reads its CPU and RAM sample.
  3. The Edge service requests Cloud metrics with the bearer token.
  4. The Edge service probes Cloud health and a short download, then applies the active network mode.
  5. The dashboard displays CPU, RAM, latency, bandwidth and connectivity.
- **Alternate path:** If the Cloud probe fails, connectivity is shown as lost and Cloud metrics are marked unavailable.
- **Postcondition:** The latest samples are stored in SQLite.

## UC-02 Select a placement strategy

- **Actor:** Operator
- **Preconditions:** The operator is signed in.
- **Trigger:** The operator selects ML-based, rule-based, Cloud-only or Edge-only.
- **Main success path:**
  1. The dashboard posts the strategy to `/api/strategy`.
  2. The Edge service stores the strategy.
  3. Later recommendations use that strategy until the operator changes it.
- **Postcondition:** Strategy selection remains a human action.

## UC-03 Recommend a placement without executing

- **Actor:** Operator
- **Preconditions:** A strategy is selected. For the ML strategy, a trained model is loaded.
- **Trigger:** The operator clicks Recommend only.
- **Main success path:**
  1. The Edge service builds the workload payload from the selected real sample, or from the operator upload, and measures its size.
  2. The feature collector records node, network and workload features.
  3. The selected strategy returns EDGE or CLOUD.
  4. The dashboard shows the location, confidence when available, and a decision-specific explanation.
- **Alternate path:** If the ML model is missing, the service uses the rule-based fallback and says so.
- **Postcondition:** No workload is executed.

## UC-04 Execute a workload with optional confirmation

- **Actor:** Operator
- **Preconditions:** UC-02 has selected a strategy.
- **Trigger:** The operator clicks Recommend and run.
- **Main success path:**
  1. The system performs the recommendation steps from UC-03.
  2. If confirmation is not required, the chosen node executes the payload.
  3. Edge execution stays local. On the single-computer demo, Edge processing is repeated until the locked slowdown factor is reached. Cloud execution uploads the payload and runs the work once.
  4. The decision, explanation, timings and transfer size are stored and shown.
- **Alternate path A:** If confirmation is required, execution waits. The operator confirms the recommendation or overrides it to EDGE or CLOUD.
- **Alternate path B:** If Cloud execution fails, the Edge node runs the same payload and records the fallback.
- **Postcondition:** The execution row records completion time, processing time and bytes transferred.

## UC-05 Compare the four strategies

- **Actor:** Operator
- **Preconditions:** Edge and Cloud are reachable or intentionally disconnected.
- **Trigger:** The operator clicks Compare 4 strategies.
- **Main success path:**
  1. The dashboard asks each strategy for a recommendation using the current workload form.
  2. The table shows four locations and four explanations.
- **Postcondition:** No workload is executed by the comparison itself.

## UC-06 Generate the labelled dataset and train models

- **Actor:** Operator or experiment script
- **Preconditions:** Edge and Cloud services are running. The continuum presets and Edge slowdown are the values locked in `docs/EXPERIMENT_DESIGN.md`.
- **Trigger:** `python scripts/reproduce.py` or `python scripts/generate_dataset.py` followed by `python -m ml.train`.
- **Main success path:**
  1. The script applies each load and network scenario.
  2. For each workload, `/api/benchmark` collects features, then executes the same payload on Edge and Cloud.
  3. The labelling rule writes EDGE or CLOUD.
  4. Training refuses the CSV if either class is missing.
  5. Otherwise training splits the CSV, trains three classifiers, and writes metrics, confusion matrices, feature-importance plots and the selected model.
- **Alternate path:** If every label is the same class, training stops with a refusal message and does not write a new selected model.
- **Postcondition:** `data/datasets/placement_dataset.csv`, `ml/models/` and `data/results/model_metrics.json` are updated.

## UC-07 Run the four-strategy experiment

- **Actor:** Operator or experiment script
- **Preconditions:** A trained model exists and both services are running.
- **Trigger:** `python scripts/run_experiments.py --clear --repeats 3`
- **Main success path:**
  1. For each scenario, repeat and workload, the script measures ground truth with a dual execution.
  2. Each strategy then recommends and executes the same seeded workload.
  3. The script stores completion time, processing time, transfer bytes, CPU, RAM and whether the recommendation matched ground truth.
  4. Summary CSV files and PNG graphs are written.
- **Postcondition:** The dashboard comparison charts can read the new experiment summary.

## UC-08 Deploy Edge and Cloud on two machines

- **Actor:** Operator
- **Preconditions:** Both machines have the project and the same API token.
- **Trigger:** The operator starts the Cloud worker on the VM and the Edge service on the laptop or Raspberry Pi.
- **Main success path:**
  1. The Cloud worker binds to the VM address and port 8001.
  2. The Edge service sets `CLOUD_URL` to the VM, `NETWORK_MODE=measured` and `EDGE_SLOWDOWN_FACTOR=1`.
  3. The operator opens the dashboard on the Edge host and signs in with the token.
- **Postcondition:** Metrics, probes and payload transfer use the real path between the two machines. Placement labels must be regenerated on that hardware.

## UC-09 Browse samples, upload a file and replay records

- **Actor:** Operator
- **Preconditions:** The operator is signed in. The shipped samples are present under `data/samples/`.
- **Trigger:** The operator opens Farm datasets, chooses a sample, uploads a file, or clicks Replay real records.
- **Main success path:**
  1. The dashboard lists the shipped datasets and their licences.
  2. The operator selects a workload and a real sample. Image samples and UAV mosaics are previewed.
  3. An uploaded CSV or image can replace the selected sample for the next run.
  4. Replay submits the next real samples of that workload and shows the last processed output.
- **Postcondition:** Each replayed record is placed and executed, and the dashboard shows the real workload result.

## UC-10 Apply a continuum network scenario

- **Actor:** Operator
- **Preconditions:** The operator is signed in. The local demo is using `NETWORK_MODE=software`.
- **Trigger:** The operator selects Good broadband, 5G, 4G, Rural cellular, Poor rural, High latency, Low bandwidth or Disconnected.
- **Main success path:**
  1. The dashboard posts the preset to `/api/network`.
  2. The Edge service stores the preset.
  3. Later probes measure the real HTTP path, then add the preset latency and any missing upload wait.
  4. The status panel shows the resulting latency, bandwidth and connectivity.
- **Alternate path:** Disconnected marks the Cloud unreachable. Cloud-bound strategies then fall back to EDGE.
- **Postcondition:** The next recommendation and execution use the selected scenario. The preset values are the ones locked in `docs/EXPERIMENT_DESIGN.md`.

## UC-11 Apply a load profile and observe node CPU

- **Actor:** Operator
- **Preconditions:** Both services are running. The operator is signed in.
- **Trigger:** The operator, or an experiment script, posts CPU and RAM targets to `/api/load`.
- **Main success path:**
  1. The Edge service writes the load profile.
  2. Each service starts busy worker processes for its own CPU target and allocates a modest RAM block for its RAM target.
  3. The monitor includes those worker processes in the node CPU sample.
  4. The dashboard shows the updated Edge and Cloud CPU.
- **Alternate path:** A target of 5% or less stops the busy workers on that node.
- **Postcondition:** Later feature snapshots include the measured CPU, which can differ from the target.

## UC-12 Keep a light irrigation check on the Edge when the link is poor

- **Actor:** Operator
- **Preconditions:** The poor rural preset is active. Workload W2 is set to small and high urgency, so the deadline is 250 ms.
- **Trigger:** The operator recommends or runs the soil-moisture workload.
- **Main success path:**
  1. The Edge service builds a small real moisture payload.
  2. The selected strategy sees high latency and a strict deadline.
  3. A strategy that keeps the job on the Edge finishes inside the deadline.
- **Alternate path:** Cloud-only sends the job to the Cloud. On the saved poor-network run, that Cloud completion was about 473 ms and missed the 250 ms deadline.
- **Postcondition:** The decision history shows the location, completion time and whether the deadline was met.

## UC-13 Offload a heavy image job when the Cloud is stronger and the link is good

- **Actor:** Operator
- **Preconditions:** The broadband preset is active. The Edge slowdown is enabled. Workload W6 is set to a mosaic size.
- **Trigger:** The operator recommends or runs the UAV workload.
- **Main success path:**
  1. The Edge service builds the mosaic from the shipped MaizeMask tiles and records the payload size.
  2. Features are collected before execution.
  3. A strategy that selects CLOUD uploads the mosaic. The Cloud processes it once. The Edge path would repeat the same work to the locked slowdown factor.
  4. The dashboard shows vegetation coverage, timings and the explanation.
- **Alternate path:** If the Cloud is unreachable, the job stays on the Edge.
- **Postcondition:** The execution record stores the chosen location and the measured completion time.
