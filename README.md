# EdgeCloud Manager

AI-based adaptive workload placement in a Cloud–Edge continuum for smart agriculture.

**Developers:** Sajid Hussain, Muhammad Salman, Younas Khan

EdgeCloud Manager monitors one Edge node and one Cloud worker, then recommends whether a smart-agriculture workload should run on the Edge or the Cloud. The operator selects the strategy. The model is decision support.

## Quick start

You do not need to create a virtual environment, install packages by hand, or edit `.env` for a first laptop demo.

1. Install **Python 3.12 or 3.14**. Python 3.11 and 3.13 also work. Python 3.15 is too new for one required package. On Windows, tick **Add python.exe to PATH**.
2. Start the project:
   - **Windows:** double-click `start.bat`
   - **macOS:** double-click `start.command`
   - **Linux:** run `./start.sh`
3. Wait while the first start creates a private environment, installs packages and opens the farmer app at [http://127.0.0.1:8000](http://127.0.0.1:8000).
4. On the farmer app, click **Open demo farm**, or create an account. The operator dashboard is at [http://127.0.0.1:8000/operator](http://127.0.0.1:8000/operator).
5. Leave the start window open. Press **Ctrl+C** or close that window to stop both services.

The first start needs the internet. Later starts work offline. Farmer and operator instructions are in [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md).

Local demo accounts, created on first start:

- Demo farmer: username `demo`, password `demo-farm`. The **Open demo farm** button uses this account.
- Demo operator: username `operator`, password `operator-demo`.

These are local demonstration accounts, not production secrets. Change them before other people can reach the machine.

If Python is missing, a port is busy, or the first download cannot reach the internet, the start window explains the problem in plain English.

## What is included

| Path | Role |
| --- | --- |
| `backend/` | FastAPI Edge service and Cloud worker |
| `ml/` | Features, training, inference and per-decision explanations |
| `frontend/` | Dashboard with Chart.js |
| `scripts/` | Local start, dataset generation, experiments, demo and reproduction |
| `data/` | CSV datasets, experiment tables and graphs |
| `ml/models/` | Trained classifiers and metrics |
| `tests/` | Unit, API and live integration tests |
| `docs/` | User guide, SRS, use cases, diagrams, test plan, backlog and traceability |
| `start.bat`, `start.sh`, `start.command` | One-click local start for Windows, Linux and macOS |

Workloads use shipped public samples. A seed chooses a real record or image. It does not invent the farm data.

- **W1** FarmKit weather-station readings: temperature, humidity and rainfall summary
- **W2** FarmKit soil-moisture and pump readings, with an irrigation flag
- **W3** PlantVillage leaf batches: greenness and brown-pixel processing
- **W4** PlantVillage leaf batches classified by the reused MobileNetV3 ONNX model
- **W5** UCI paddy-field analytics over a sample or the full table, with FarmKit soil lab rows
- **W6** MaizeMask UAV tiles and mosaics: vegetation coverage on the real imagery

Sources, licences and the measured disease-model accuracy are in `docs/DATASETS.md`. The locked continuum parameters are in `docs/EXPERIMENT_DESIGN.md`. The dashboard can browse those samples, preview images, accept a CSV or image upload, and replay a short stream of real records.

Placement strategies:

1. **ML-based** — trained classifier with an explanation of that decision
2. **Rule-based** — documented size, deadline, CPU and latency thresholds
3. **Cloud-only** — Cloud when reachable, otherwise Edge fallback
4. **Edge-only** — every workload stays on the Edge node

## Requirements

- Python 3.11 or newer
- pip
- A modern browser
- Graphviz only if you want to rebuild the diagram PNGs

## Let other people reach the app

The one-click start binds to this computer only. To let phones or other computers on the same network open the farmer app:

1. Start the project once so `.env` exists.
2. Edit `.env` and set `EDGE_HOST=0.0.0.0` and `CLOUD_HOST=0.0.0.0`. Keep `CLOUD_URL=http://127.0.0.1:8001` if both services stay on this machine.
3. Restart with the start file.
4. On another device, open `http://<this-computer-ip>:8000`.
5. Create real farmer accounts. Do not share the demo passwords or the `.env` token on a public network.

For a Cloud VM, also set a private `EDGECLOUD_API_TOKEN`, keep the operator view behind the operator account, and put the site behind HTTPS if it is on the public internet. The Edge service still talks to the Cloud worker with that token.

## Manual setup (optional)

The one-click start files above are enough for a laptop demo. Use the commands below only if you want to manage the virtual environment yourself.

## Local setup

Linux, Raspberry Pi or a Cloud VM:

```bash
cd EdgeCloud-Manager
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Windows PowerShell:

```powershell
cd EdgeCloud-Manager
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env` and set a private `EDGECLOUD_API_TOKEN`. Do not commit `.env`.

`python scripts/run_local.py` can create `.env` for a first laptop demo if the file is missing.

The sample datasets are already in `data/samples/`. To download the same public sources again:

```bash
python scripts/fetch_datasets.py
python scripts/evaluate_disease_model.py
```

## Run Edge, Cloud and the dashboard

One terminal:

```bash
python scripts/run_local.py --skip-bootstrap
```

This starts the Cloud worker on `127.0.0.1:8001` and the Edge service on `127.0.0.1:8000`.

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

On a local demo, the dashboard signs in automatically for a browser on the same computer. From another machine, enter the token from `.env`.

Separate terminals, if preferred:

```bash
python -m backend.cloud_app
python -m backend.edge_app
```

Health checks:

- [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)
- [http://127.0.0.1:8001/health](http://127.0.0.1:8001/health)

## Two-machine deployment

Use this when the Edge node is a laptop or Raspberry Pi and the Cloud worker is a VM.

1. Copy the project to both machines and install `requirements.txt`.
2. Put the **same** `EDGECLOUD_API_TOKEN` in both `.env` files.
3. On the Cloud VM:

```bash
# .env on the Cloud VM
CLOUD_HOST=0.0.0.0
CLOUD_PORT=8001
NODE_METRICS=host
EDGECLOUD_API_TOKEN=the-shared-private-token

python -m backend.cloud_app
```

Open port `8001` on the VM firewall to the Edge node only.

4. On the Edge node:

```bash
# .env on the Edge node
EDGE_HOST=0.0.0.0
EDGE_PORT=8000
CLOUD_URL=http://<cloud-vm-ip>:8001
NETWORK_MODE=measured
NODE_METRICS=host
EDGE_CPU_AFFINITY=
EDGE_COMPUTE_PASSES=1
EDGE_SLOWDOWN_FACTOR=1
DASHBOARD_AUTO_LOGIN=0
EDGECLOUD_API_TOKEN=the-shared-private-token

python -m backend.edge_app
```

5. Open `http://<edge-host>:8000` and sign in with the token.

`NETWORK_MODE=measured` reports the live HTTP probe. Optional Linux shaping:

```bash
sudo bash scripts/emulate_network_linux.sh apply eth0 100 10
sudo bash scripts/emulate_network_linux.sh clear eth0
```

After moving to new hardware, regenerate the dataset and retrain. The saved models describe the machine that produced the measurements.

## What is measured and what is emulated

Measured on every run:

- Edge and Cloud CPU/RAM samples
- HTTP round-trip time and a short bandwidth probe
- Workload payload size
- Edge processing time
- Cloud processing time
- End-to-end Cloud completion time, including upload of the real payload
- Bytes sent to and returned from the Cloud worker

Local single-computer demos also use two explicit settings:

- `NETWORK_MODE=software` measures the real HTTP path, then adds the selected continuum preset. Good broadband, 5G and 4G use FCC 24-136 figures. Rural and poor presets use the AT&T rural Hawaii trace. Packet loss is not replayed. See `docs/DATASETS.md` and `docs/EXPERIMENT_DESIGN.md`.
- `EDGE_SLOWDOWN_FACTOR=3.803030303030303` repeats Edge work to the MobileNetV3 Small ratio reported by Tarek et al., Electronics 2022: 251 ms on a Raspberry Pi 4 and 66 ms on the workstation. Cloud execution runs once. This is emulation. A two-machine run sets the factor to 1 and remeasures.

`data/results/machine.json` records the machine and modes used for the saved experiment.

## Demo walkthrough

Keep the services running and open the dashboard.

1. Confirm the health pill says **Edge and Cloud linked**.
2. In **Farm datasets**, choose workload **W4**, pick a PlantVillage leaf, and check the image preview.
3. Click **Recommend and run**. The workload output shows the model class and confidence for that leaf.
4. Choose **W2**, pick a soil-moisture sample, and run it. The output shows the real moisture summary and the irrigation flag.
5. Click **Replay real records** to place the next few shipped samples of the selected workload.
6. Click **Compare 4 strategies**. The table shows four recommendations for the same live features and does not execute the job.
7. Set the network scenario to **Poor rural link**, choose **W6**, and compare again. The other presets cover good broadband, 5G, 4G, rural cellular, high latency, low bandwidth and disconnected.
8. Turn on **Require confirmation before dispatch**, submit a workload, then confirm or override.
9. Scroll to the experiment charts. They come from the saved four-strategy run.

Command-line demo:

```bash
python scripts/demo.py
```

## Regenerate dataset, models and experiments

From the project root, with the virtual environment active:

```bash
python scripts/reproduce.py
```

That command:

1. Starts Edge and Cloud if they are not already running
2. Measures a labelled dataset with `/api/benchmark`
3. Trains Decision Tree, Random Forest and Logistic Regression
4. Runs the four strategies for 3 repeats of scenarios A–F
5. Writes CSV tables and PNG graphs under `data/results/`

Useful shorter commands:

```bash
python scripts/generate_dataset.py --repeats 1
python -m ml.train
python scripts/plot_eda.py
python -m ml.evaluate
python scripts/run_experiments.py --clear --repeats 3
python scripts/run_experiments.py --quick --repeats 1

Training refuses a labelled CSV that does not contain both EDGE and CLOUD.
```

## Labelling rule

Each dataset row executes the same payload on Edge and Cloud.

1. If the Cloud is unreachable or fails, the label is `EDGE`.
2. If only one location meets the deadline, that location is the label.
3. Otherwise the lower completion time wins.
4. If the times differ by less than 5%, the label is `EDGE`.

## Rule-based baseline

- Cloud unreachable → Edge
- Workload at most 80 KB and deadline at most 500 ms → Edge
- Workload at least 180 KB, latency at most 80 ms and Cloud CPU below 80% → Cloud
- Edge CPU at least 70% and Cloud CPU below 80% → Cloud
- otherwise Edge

## Tests

```bash
python -m pytest -q
```

The integration tests start Edge and Cloud on ports 18000 and 18001.

## Project layout

```text
backend/          Edge service, Cloud worker, monitoring, placement
ml/               training, inference, explanations
frontend/         dashboard
scripts/          local run, dataset, experiments, reproduce, demo
data/             sample datasets, placement CSV and experiment results
docs/             SRS, use cases, diagrams, tests, backlog, traceability, dataset notes
tests/            unit, API and integration tests
.env.example      configuration template without a real secret
```

## Documentation

Further documentation is in [`docs/`](docs/). Start with [`docs/USER_GUIDE.md`](docs/USER_GUIDE.md) if you are presenting the dashboard.

The PlantDoc evaluation images are not bundled. The recorded result is in `data/results/disease_model_eval.json`.

## Notes

- Strategy selection stays under operator control during a demonstration.
- Retrain after changing hardware, `EDGE_SLOWDOWN_FACTOR` or the network presets.
- The saved placement dataset for this revision has 324 rows: 233 EDGE and 91 CLOUD.
- Saved experiment numbers are measurements from the machine recorded in `data/results/machine.json`.
- Out of scope: multi-cloud orchestration, Kubernetes, deep or reinforcement learning, and fully autonomous placement.
