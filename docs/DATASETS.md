# Datasets, licences and how they are used

This prototype uses public farm, image and network data. The repository ships a working subset under `data/samples/` and the pretrained disease model under `ml/models/disease/`. `python scripts/fetch_datasets.py` downloads the same sources again and rebuilds the subset.

Nothing in the six workloads is generated from a random seed. A seed only chooses which real sample or time window is used, so a run can be repeated.

## Workload inputs

| Workload | Real input | What the workload returns |
| --- | --- | --- |
| W1 Temperature / humidity | UC Merced FarmKit weather station CSV | Mean, minimum and maximum temperature, mean humidity, rainfall sum, and a demo heat or humidity alert |
| W2 Soil moisture | FarmKit soil-moisture probes, plus pump-site flow readings | Shallow moisture summary, irrigation flag, and recent pump flow |
| W3 Image processing | PlantVillage leaf photographs | Median-filtered greenness index and brown-pixel ratio |
| W4 Crop-disease classification | The same PlantVillage photographs | Class, confidence and top-3 labels from the reused ONNX model |
| W5 Farm-data analysis | UCI Paddy Dataset, with FarmKit soil lab rows attached | Yield summary, yield by variety, irrigation/yield correlation, and soil analyte means |
| W6 UAV processing | MaizeMask UAV field tiles | Tile vegetation index and the fraction of pixels where green exceeds red |

Operators can also upload a CSV for W1, W2 or W5, or a JPEG/PNG for W3, W4 or W6.

## Sources

### UC Merced Experimental Smart Farm, FarmKit

- API guide: https://esf.ucmerced.edu/docs/api
- Licence stated on that page: CC BY 4.0. All public data is CC BY 4.0.
- Weather sensor `ed62b6c8-b4e1-4a38-8d2d-8893b374ebf0`, window 2026-11-01 to 2026-11-04, shipped as `data/samples/weather_station.csv`.
- Soil moisture sensor `c20bb4e8-1324-485f-ad7b-a299d642f2bf` (EC Tower Soil Moisture), window 2026-10-01 to 2026-10-20, shipped as `data/samples/soil_moisture.csv`. Units are m³/m³.
- A second probe, sensor `fcf9f54e-268d-444c-9d3d-927cfe3ab636` (Sensor 22375439), is shipped as `data/samples/soil_moisture_dry_probe.csv` because its 7.5 cm readings are lower than the EC Tower probe.
- Pump Site Monitoring sensor `5ac531bc-1dab-4848-bdc5-5d55a0fb7bf7`, window 2026-10-01 to 2026-10-08, shipped as `data/samples/irrigation_pump.csv`. Flow rate is in US gallons per minute.
- Soil lab results: https://esf.ucmerced.edu/api/ogc/collections/soil-samples/items?f=csv, first 400 shipped rows in `data/samples/soil_samples.csv`.
- Citation: University of California, Merced, Experimental Smart Farm, FarmKit Data API, https://esf.ucmerced.edu/docs/api.

Sensor ESF03 was inspected and not used. In the downloaded window its water-content values were zero at every depth.

The irrigation flag uses a demo threshold of 0.18 m³/m³ on the 7.5 cm readings. That threshold is an operator rule for this prototype. It is not a crop-specific agronomic prescription.

### PlantVillage

- Dataset page: https://huggingface.co/datasets/mohanty/PlantVillage
- Image files used here were downloaded from https://github.com/spMohanty/PlantVillage-Dataset
- Licence on the Hugging Face dataset card: CC BY-SA 3.0. Redistributed sample images remain under CC BY-SA 3.0.
- Paper: Mohanty, Hughes and Salathé, "Using Deep Learning for Image-Based Plant Disease Detection", Frontiers in Plant Science, 2016. DOI 10.3389/fpls.2016.01419.
- Shipped browse images: `data/samples/plantvillage/`.
- Evaluation images: `data/samples/plantvillage_eval/`. These are files 13–20 of each of the 15 class listings used by the model. They are a fixed slice, not a random redraw of the full PlantVillage test split.

### Pretrained disease model

- Model: https://huggingface.co/imaflower/plantvillage-mobilenetv3
- Licence on the Hugging Face model API: MIT.
- Files: `model.onnx`, `model.onnx.data`, `class_names.json`, `training_config.json`.
- `training_config.json` names the architecture `mobilenet_v3_small`. The model card also describes the export as an ONNX classifier over 15 PlantVillage classes.
- Inference preprocessing used by this project: convert to RGB, resize the shortest edge to 256, centre-crop 224, scale to 0–1, then normalise with ImageNet mean and standard deviation. This matches the ONNX usage example on the model card.
- The model card reports its own test accuracy. That number is not a result of this project. The accuracy measured here is written by `python scripts/evaluate_disease_model.py` to `data/results/disease_model_eval.json`.
- PlantVillage listing slice, `data/samples/plantvillage_eval/`, 120 images: 120 correct, accuracy 1.0. The reused model was trained on PlantVillage, so this score can overlap the training distribution. It is not a field-photo result.
- PlantDoc official test images, `data/samples/plantdoc_eval/`, 102 images whose classes map onto the model: 29 correct, accuracy 0.2843. This is the primary disease-model figure for the continuum revision.
- No new deep model is trained. Placement still uses the scikit-learn Decision Tree, Random Forest and Logistic Regression models required by the proposal.

### Leaf-photo gate

Before a W3 or W4 photo is accepted, the app checks that the picture looks like a single leaf. The checker uses frozen ImageNet MobileNetV2 embeddings and a linear probe in `ml/models/leaf_gate/`. It does not retrain the disease model. A blank image is rejected before the probe runs.

The threshold `0.50` was chosen from a calibration split only. The rates below are the held-out report from `python scripts/evaluate_leaf_gate.py`, also stored in `data/results/leaf_gate_eval.json`.

| Hold-out set | Images | Result |
| --- | --- | --- |
| PlantVillage lab leaves, including diseased leaves | 61 | 60 accepted, 98.4% |
| PlantDoc field leaf photographs | 236 | 235 accepted, 99.6% |
| ImageNet sample photographs, non-leaf hold-out | 150 | 148 rejected, 98.7% |
| Extra real non-leaf photographs, including green objects | 31 | 26 rejected, 83.9% |
| MaizeMask UAV field tiles, not a single-leaf photo | 4 | 4 rejected, 100% |

Calibration, not used for the reported rates: 60/60 PlantVillage leaves accepted, 350/352 PlantDoc training leaves accepted, 146/150 ImageNet non-leaf images rejected.

Limitations: one diseased PlantVillage spider-mite leaf in the hold-out was rejected. The one rejected PlantDoc file, `Tomato mold leaf/BIGSD.jpg`, is a presentation slide rather than a leaf photograph. Some non-leaf pictures still pass, including a brick wall, a plain blue wall, peas, a red apple and watermelon slices. The gate is a photo check, not a diagnosis, and it can still make mistakes on unusual pictures.

### PlantDoc

- Dataset: https://github.com/pratikkayal/PlantDoc-Dataset
- Licence: CC BY 4.0
- Citation: Singh, Jain, Jain, Kayal, Kumawat and Batra, "PlantDoc: A Dataset for Visual Plant Disease Detection", CoDS-COMAD 2020.
- Shipped evaluation subset: `data/samples/plantdoc_eval/`, official test images for the 12 model classes that have a PlantDoc test folder.
- These photographs were collected in field conditions. They are not PlantVillage lab images.

### UCI Paddy Dataset

- Page: https://archive.ics.uci.edu/dataset/1186/paddy+dataset
- DOI: 10.24432/C55W3J
- Licence stated on the UCI page: Creative Commons Attribution 4.0 International (CC BY 4.0).
- Creator listed by UCI: Muthukumaran Subramaniyan.
- Related paper listed by UCI: Muthukumaran S, John Peter K, Dilipkumar E, Savithri S and Senbagam K, "A Hybrid Machine Learning Model with Combined Wrapper Feature Selection Techniques to Improve the Yield of Paddy", International Journal of Electronics and Communication Engineering, 2023.
- Shipped file: `data/samples/paddy_fields.csv` (2,789 field rows).

### MaizeMask UAV imagery

- Repackaged dataset: https://huggingface.co/datasets/berkimren/maizemask-uav-maize-weed-yoloseg
- Original DOI: https://doi.org/10.5281/zenodo.23683960
- Licence stated on the Hugging Face card: CC BY 4.0, same as the original.
- Citation: Pham, Hoang, Do, Vu and Ho (2026). MaizeMask: Low-Cost UAV RGB Dataset for Hybrid Weed-Region and Visible Maize Instance Segmentation (v1.1.0). Zenodo. DOI 10.5281/zenodo.23683960.
- The prototype ships 12 test tiles, converted from the published 640×640 PNG files to JPEG, in `data/samples/uav/`.
- W6 measures vegetation on those tiles. It does not run a trained weed detector.

### NUWiNS Hawaii road-test traces

- Repository: https://github.com/NUWiNS/sigmetrics26-exploring-the-5g-digital-divide-in-the-non-contiguous-us-leo-satellites-to-the-rescue
- Dataset licence: CC-BY-4.0, file `LICENSE-DATA`.
- Paper: Wang, Ghoshal, Feng, Khan, Dinh, Basit, Yu, Hu and Koutsonikolas, "Exploring the 5G Digital Divide in the Non-Contiguous US: LEO Satellites to the Rescue?", SIGMETRICS 2026. DOI 10.1145/3771568.
- Used files: processed AT&T ping and TCP uplink traces from `hawaii_road_test_202408`, rural rows only. Cloud execution uploads the farm payload, so the rural presets use uplink bandwidth.
- Shipped extracts: `data/samples/network_rural_rtt.csv`, `data/samples/network_rural_throughput.csv`, `data/samples/network_presets.json`.

## Network scenarios: measured, trace-driven and emulated

| Piece | Status |
| --- | --- |
| HTTP round trip and a short download between the Edge process and the Cloud process | Measured on the machine that runs the prototype |
| Broadband, 5G and 4G latency and upload | FCC Communications Marketplace Report, FCC 24-136, United States 2023 figures |
| Rural and poor latency and upload | AT&T rural rows of the Hawaii trace |
| Extra delay and any missing upload wait in `NETWORK_MODE=software` | Emulated after the real HTTP transfer |
| Packet loss | Not replayed. Software presets set packet loss to 0, except the disconnected scenario |
| Disconnected | Operator scenario, not a trace percentile |
| Starlink rows | Not used as the farm baseline |
| Hawaii urban AT&T rows | Inspected and not used as the good cellular case. Urban RTT median on that road test was 113 ms |

Locked presets:

- normal: 20.6 ms, 20.0 Mbps upload. FCC 24-136 US 2023 mean fixed latency and residential median upstream.
- fiveg: 32.6 ms, 22.6 Mbps. FCC 24-136 US 2023 5G-NR mean latency and mean upload.
- fourg: 45.3 ms, 8.8 Mbps. FCC 24-136 US 2023 4G LTE mean latency and mean upload.
- rural: 126.0 ms, 8.389 Mbps. Hawaii AT&T rural RTT median and positive uplink median.
- poor: 423.0 ms, 1.049 Mbps. Hawaii AT&T rural RTT 90th percentile and positive uplink 10th percentile.
- high latency: 423.0 ms, 8.389 Mbps.
- low bandwidth: 126.0 ms, 1.049 Mbps.

Zero-throughput rows are excluded from the bandwidth percentiles. The exact milliseconds and Mbps are stored in `data/samples/network_presets.json`. The design lock is `docs/EXPERIMENT_DESIGN.md`.

`NETWORK_MODE=measured` ignores these presets and reports only the live probe.

## Edge versus Cloud capacity figures

The placement labels in this repository come from timed runs on the machine recorded in `data/results/machine.json`. Both services ran as local processes on that machine unless a two-machine deployment was used.

Published hardware figures are not measurements made by this project. The local demo uses the MobileNetV3 Small pair below as a locked slowdown factor:

- Tarek, Aly, Eisa and Abul-Soud, "Optimized Deep Learning Algorithms for Tomato Leaf Disease Detection with Hardware Deployment", Electronics 2022, 11(1), 140. DOI 10.3390/electronics11010140.
- That paper reports MobileNetV3 Small prediction time of 66 ms on its workstation and 251 ms on a Raspberry Pi 4, and MobileNetV3 Large prediction time of 50 ms and 348 ms on the same two machines.

The local single-computer demo uses that MobileNetV3 Small ratio as `EDGE_SLOWDOWN_FACTOR = 251 / 66`. Edge execution repeats the real workload until processing time reaches that multiple of the first pass. Cloud execution runs once. This is disclosed emulation. The evaluation VM is neither the paper's workstation nor a Raspberry Pi. A two-machine run on a real farm device sets `EDGE_SLOWDOWN_FACTOR=1` and remeasures.

## Fetching more

```bash
python scripts/fetch_datasets.py
python scripts/evaluate_disease_model.py
```

The fetch script downloads FarmKit CSVs, the UCI paddy file, PlantVillage sample images, the ONNX model, the MaizeMask archive and the Hawaii processed traces. It then writes the same sample layout the dashboard already reads. The PlantDoc evaluation subset is shipped in `data/samples/plantdoc_eval/` and is not rebuilt by that script.
