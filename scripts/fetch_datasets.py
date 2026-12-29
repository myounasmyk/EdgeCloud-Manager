"""Download public farm, image, model and network files, then rebuild data/samples.

The repository already ships a working subset. Run this script to refresh that
subset or to pull the same sources again:

    python scripts/fetch_datasets.py

Licences and citations are listed in docs/DATASETS.md. The script keeps only
the sample sizes used by the prototype.
"""

from __future__ import annotations

import csv
import io
import json
import re
import sys
import tarfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "data" / "samples"
MODEL_DIR = ROOT / "ml" / "models" / "disease"
RAW = ROOT / "data" / "runtime" / "downloads"

FARMKIT = "https://esf.ucmerced.edu/api/ogc/collections/sensors/items"
WEATHER_SENSOR = "ed62b6c8-b4e1-4a38-8d2d-8893b374ebf0"
MOISTURE_SENSOR = "c20bb4e8-1324-485f-ad7b-a299d642f2bf"
DRY_MOISTURE_SENSOR = "fcf9f54e-268d-444c-9d3d-927cfe3ab636"
PUMP_SENSOR = "5ac531bc-1dab-4848-bdc5-5d55a0fb7bf7"
PADDY_URL = "https://archive.ics.uci.edu/static/public/1186/paddy+dataset.zip"
MODEL_BASE = "https://huggingface.co/imaflower/plantvillage-mobilenetv3/resolve/main"
UAV_URL = "https://huggingface.co/datasets/berkimren/maizemask-uav-maize-weed-yoloseg/resolve/main/MaizeMask_EVREN_YOLOSEG.zip"
HAWAII_URL = (
    "https://github.com/NUWiNS/sigmetrics26-exploring-the-5g-digital-divide-in-the-non-contiguous-us-leo-satellites-to-the-rescue/"
    "raw/main/datasets/hawaii_road_test_202408.processed.tar.gz"
)
SOIL_URL = "https://esf.ucmerced.edu/api/ogc/collections/soil-samples/items?f=csv&limit=400"

PLANT_FOLDERS = {
    "Pepper__bell___Bacterial_spot": "Pepper,_bell___Bacterial_spot",
    "Pepper__bell___healthy": "Pepper,_bell___healthy",
    "Potato___Early_blight": "Potato___Early_blight",
    "Potato___Late_blight": "Potato___Late_blight",
    "Potato___healthy": "Potato___healthy",
    "Tomato_Bacterial_spot": "Tomato___Bacterial_spot",
    "Tomato_Early_blight": "Tomato___Early_blight",
    "Tomato_Late_blight": "Tomato___Late_blight",
    "Tomato_Leaf_Mold": "Tomato___Leaf_Mold",
    "Tomato_Septoria_leaf_spot": "Tomato___Septoria_leaf_spot",
    "Tomato_Spider_mites_Two_spotted_spider_mite": "Tomato___Spider_mites Two-spotted_spider_mite",
    "Tomato__Target_Spot": "Tomato___Target_Spot",
    "Tomato__Tomato_YellowLeaf__Curl_Virus": "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato__Tomato_mosaic_virus": "Tomato___Tomato_mosaic_virus",
    "Tomato_healthy": "Tomato___healthy",
}


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "EdgeCloudManager/2.0"})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def farmkit_csv(sensor_id: str, start: str, end: str, limit: int = 10000) -> bytes:
    url = (
        f"{FARMKIT}/{sensor_id}/measurements?datetime={start}/{end}"
        f"&interval=raw&f=csv&limit={limit}"
    )
    return fetch(url)


def write_csv_head(raw: bytes, dest: Path, rows: int) -> None:
    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    selected = []
    for index, row in enumerate(reader):
        if index >= rows:
            break
        selected.append(row)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=reader.fieldnames)
        writer.writeheader()
        writer.writerows(selected)


def plantvillage_names(folder: str) -> list[str]:
    url = "https://github.com/spMohanty/PlantVillage-Dataset/tree/master/raw/color/" + urllib.parse.quote(folder)
    html = fetch(url).decode("utf-8", "replace")
    names = []
    for raw in re.findall(re.escape(folder) + r"/([^\"?]+)", html):
        name = urllib.parse.unquote(raw)
        if name.lower().endswith((".jpg", ".jpeg", ".png")) and name not in names:
            names.append(name)
    names.sort()
    if len(names) < 20:
        raise RuntimeError(f"PlantVillage listing for {folder} returned {len(names)} files")
    return names


def download_plantvillage() -> None:
    ship = SAMPLES / "plantvillage"
    evaluation = SAMPLES / "plantvillage_eval"
    ship.mkdir(parents=True, exist_ok=True)
    evaluation.mkdir(parents=True, exist_ok=True)
    shipped = []
    evaluated = []
    for label, folder in PLANT_FOLDERS.items():
        names = plantvillage_names(folder)
        for name in names[:6]:
            safe = folder.replace(",", "").replace(" ", "_") + "__" + name
            source = (
                "https://raw.githubusercontent.com/spMohanty/PlantVillage-Dataset/master/raw/color/"
                + urllib.parse.quote(folder)
                + "/"
                + urllib.parse.quote(name)
            )
            dest = ship / safe
            if not dest.exists():
                dest.write_bytes(fetch(source))
            shipped.append({"class": folder, "model_label": label, "file": safe, "source": source, "bytes": dest.stat().st_size})
        for name in names[12:20]:
            safe = folder.replace(",", "").replace(" ", "_") + "__" + name
            source = (
                "https://raw.githubusercontent.com/spMohanty/PlantVillage-Dataset/master/raw/color/"
                + urllib.parse.quote(folder)
                + "/"
                + urllib.parse.quote(name)
            )
            dest = evaluation / safe
            if not dest.exists():
                dest.write_bytes(fetch(source))
            evaluated.append({"class": folder, "model_label": label, "file": safe, "source": source, "bytes": dest.stat().st_size})
        print(f"PlantVillage {folder}: shipped and evaluation images ready")
    (ship / "manifest.json").write_text(json.dumps(shipped, indent=2), encoding="utf-8")
    (evaluation / "manifest.json").write_text(json.dumps(evaluated, indent=2), encoding="utf-8")


def download_model() -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    for name in ("model.onnx", "model.onnx.data", "class_names.json", "training_config.json"):
        dest = MODEL_DIR / name
        if not dest.exists():
            dest.write_bytes(fetch(f"{MODEL_BASE}/{name}"))
        print(f"model {name}: {dest.stat().st_size} bytes")


def download_uav() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    archive = RAW / "MaizeMask_EVREN_YOLOSEG.zip"
    if not archive.exists():
        print("Downloading MaizeMask UAV archive")
        archive.write_bytes(fetch(UAV_URL))
    from PIL import Image

    out = SAMPLES / "uav"
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as zipped:
        names = [name for name in zipped.namelist() if name.startswith("test/images/") and name.endswith(".png")][:12]
        for name in names:
            image = Image.open(io.BytesIO(zipped.read(name))).convert("RGB")
            dest = out / (Path(name).stem + ".jpg")
            image.save(dest, format="JPEG", quality=85)
            print(f"UAV {dest.name}")


def download_hawaii() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    archive = RAW / "hawaii_road_test_202408.processed.tar.gz"
    if not archive.exists():
        print("Downloading Hawaii road-test traces")
        archive.write_bytes(fetch(HAWAII_URL))
    extract_to = RAW / "hawaii"
    extract_to.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as tar:
        tar.extractall(extract_to)
    import pandas as pd

    root = next(extract_to.rglob("processed"))
    ping = pd.read_csv(root / "ping" / "att_ping.csv")
    uplink = pd.read_csv(root / "throughput" / "att_tcp_uplink.csv")
    rural_ping = ping[ping.area == "rural"]
    rural_uplink = uplink[(uplink.area == "rural") & (uplink.throughput_mbps > 0)]
    rural_ping[["time", "rtt_ms", "operator", "actual_tech", "area"]].head(2500).to_csv(
        SAMPLES / "network_rural_rtt.csv", index=False
    )
    rural_uplink[["time", "throughput_mbps", "area"]].head(2500).to_csv(
        SAMPLES / "network_rural_throughput.csv", index=False
    )
    rtt_p50 = round(float(rural_ping.rtt_ms.median()), 1)
    rtt_p90 = round(float(rural_ping.rtt_ms.quantile(0.9)), 1)
    up_p50 = round(float(rural_uplink.throughput_mbps.median()), 3)
    up_p10 = round(float(rural_uplink.throughput_mbps.quantile(0.10)), 3)
    presets = {
        "locked_before_rerun": True,
        "design_note": "docs/EXPERIMENT_DESIGN.md",
        "bandwidth_direction": "upload, because Cloud execution sends the farm payload from the Edge node",
        "measured_from_trace": {
            "rural_rtt_ms_p50": rtt_p50,
            "rural_rtt_ms_p90": rtt_p90,
            "rural_uplink_mbps_p10_positive": up_p10,
            "rural_uplink_mbps_p50_positive": up_p50,
            "rural_ping_rows": int(len(rural_ping)),
            "rural_positive_uplink_rows": int(len(rural_uplink)),
        },
        "presets": {
            "normal": {"latency_ms": 20.6, "bandwidth_mbps": 20.0, "connected": True, "packet_loss": 0.0, "basis": "FCC 24-136 US 2023 mean fixed latency and residential median upstream"},
            "fiveg": {"latency_ms": 32.6, "bandwidth_mbps": 22.6, "connected": True, "packet_loss": 0.0, "basis": "FCC 24-136 US 2023 5G-NR mean latency and mean upload"},
            "fourg": {"latency_ms": 45.3, "bandwidth_mbps": 8.8, "connected": True, "packet_loss": 0.0, "basis": "FCC 24-136 US 2023 4G LTE mean latency and mean upload"},
            "rural": {"latency_ms": rtt_p50, "bandwidth_mbps": up_p50, "connected": True, "packet_loss": 0.0, "basis": "AT&T rural RTT median and positive uplink median"},
            "poor": {"latency_ms": rtt_p90, "bandwidth_mbps": up_p10, "connected": True, "packet_loss": 0.0, "basis": "AT&T rural RTT p90 and positive uplink p10"},
            "high_latency": {"latency_ms": rtt_p90, "bandwidth_mbps": up_p50, "connected": True, "packet_loss": 0.0, "basis": "AT&T rural RTT p90 with positive uplink median"},
            "low_bandwidth": {"latency_ms": rtt_p50, "bandwidth_mbps": up_p10, "connected": True, "packet_loss": 0.0, "basis": "AT&T rural RTT median with positive uplink p10"},
            "disconnected": {"latency_ms": 0.0, "bandwidth_mbps": 0.0, "connected": False, "packet_loss": 1.0, "basis": "operator scenario, not a trace percentile"},
        },
    }
    (SAMPLES / "network_presets.json").write_text(json.dumps(presets, indent=2), encoding="utf-8")
    print("Continuum network presets written")


def main() -> None:
    SAMPLES.mkdir(parents=True, exist_ok=True)
    (SAMPLES / "weather_station.csv").write_bytes(farmkit_csv(WEATHER_SENSOR, "2026-11-01", "2026-11-04"))
    (SAMPLES / "soil_moisture.csv").write_bytes(farmkit_csv(MOISTURE_SENSOR, "2026-10-01", "2026-10-20"))
    (SAMPLES / "soil_moisture_dry_probe.csv").write_bytes(farmkit_csv(DRY_MOISTURE_SENSOR, "2026-10-01", "2026-10-20"))
    (SAMPLES / "irrigation_pump.csv").write_bytes(farmkit_csv(PUMP_SENSOR, "2026-10-01", "2026-10-08", limit=8000))
    write_csv_head(fetch(SOIL_URL), SAMPLES / "soil_samples.csv", 400)
    paddy_zip = fetch(PADDY_URL)
    with zipfile.ZipFile(io.BytesIO(paddy_zip)) as zipped:
        csv_name = next(name for name in zipped.namelist() if name.endswith(".csv"))
        (SAMPLES / "paddy_fields.csv").write_bytes(zipped.read(csv_name))
    download_plantvillage()
    download_model()
    download_uav()
    download_hawaii()
    print(f"Sample data written under {SAMPLES}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001 - the fetch script should show the failed source
        print(f"Dataset fetch failed: {exc}", file=sys.stderr)
        raise
