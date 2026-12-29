"""Edge FastAPI service: monitoring, placement, execution and dashboard host."""

from __future__ import annotations

import os
import time
from typing import Any

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.auth import (
    SESSION_COOKIE,
    auth_headers,
    create_session,
    drop_session,
    maybe_auto_login,
    public_auth_state,
    require_dashboard_auth,
    require_signed_in,
    require_token,
    tokens_match,
)
from backend.config import (
    CLOUD_URL,
    CORS_ORIGINS,
    EDGE_CPU_AFFINITY,
    EDGE_HOST,
    EDGE_PORT,
    FRONTEND_DIR,
    NETWORK_MODE,
    NODE_METRICS,
    REQUIRE_CONFIRMATION,
    STRATEGIES,
    STRATEGY_LABELS,
    WORKLOAD_LABELS,
    WORKLOAD_TYPES,
    ensure_directories,
    require_api_token,
)
from backend import db
from backend.collector import FeatureCollector
from backend.controller import PlacementController
from backend.executor import benchmark_both, execute_local
from backend.http_client import get_client
from backend.load import apply_local_load, load_profile, save_profile as save_load_profile
from backend.monitor import ResourceMonitor
from backend.network import load_profile as load_network_profile
from backend.network import probe_cloud, save_profile as save_network_profile
from backend.datasets import image_path_for_sample, list_datasets, list_samples, load_upload, save_upload
from backend.farmer_advice import advice_from_result
from backend.workloads import SIZE_CLASSES, URGENCY_LEVELS, build_workload_spec, public_spec
from ml.engine import ENGINE
from ml.inference import load_metrics

ensure_directories()
require_api_token()
db.init_db()

app = FastAPI(title="EdgeCloud Manager Edge Service", version="2.0.0")
if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )

monitor = ResourceMonitor("edge")
STATE = {
    "strategy": db.get_setting("strategy", "ml_based") or "ml_based",
    "require_confirmation": (db.get_setting("require_confirmation") or ("1" if REQUIRE_CONFIRMATION else "0")) == "1",
}
controller = PlacementController(STATE["strategy"])


class WorkloadRequest(BaseModel):
    workload_type: str = Field(default="W2")
    size_class: str = Field(default="medium")
    urgency: str | None = None
    seed: int | None = None
    sample_id: str | None = None
    upload_id: str | None = None
    strategy: str | None = None
    confirm: bool | None = None
    override_location: str | None = None


class StrategyRequest(BaseModel):
    strategy: str
    require_confirmation: bool | None = None


class NetworkRequest(BaseModel):
    preset: str | None = None
    latency_ms: float | None = None
    bandwidth_mbps: float | None = None
    connected: bool | None = None
    packet_loss: float | None = None


class LoadRequest(BaseModel):
    edge_cpu_target: int = 0
    edge_ram_target: int = 0
    cloud_cpu_target: int = 0
    cloud_ram_target: int = 0


class ConfirmRequest(BaseModel):
    location: str | None = None


class LoginRequest(BaseModel):
    token: str | None = None
    username: str | None = None
    password: str | None = None


class ReplayRequest(BaseModel):
    workload_type: str = "W1"
    size_class: str = "small"
    urgency: str | None = None
    count: int = Field(default=4, ge=1, le=8)
    strategy: str | None = None


class FarmerAdviceRequest(BaseModel):
    workload_type: str
    result: dict[str, Any] | None = None


def fetch_cloud_metrics() -> dict[str, Any]:
    try:
        response = get_client().get(f"{CLOUD_URL}/metrics", headers=auth_headers(), timeout=2.5)
        response.raise_for_status()
        return response.json()
    except Exception as exc:  # noqa: BLE001
        return {"cpu": 0.0, "ram": 0.0, "cpu_avg": 0.0, "ram_avg": 0.0, "error": str(exc)}


collector = FeatureCollector(monitor, fetch_cloud_metrics=fetch_cloud_metrics, probe_network=probe_cloud)


def apply_edge_affinity() -> None:
    if not EDGE_CPU_AFFINITY:
        return
    cores = {int(part) for part in EDGE_CPU_AFFINITY.split(",") if part.strip().isdigit()}
    if not cores:
        return
    try:
        os.sched_setaffinity(0, cores)
    except (AttributeError, OSError):
        pass


def dispatch(spec: dict[str, Any], location: str, strategy: str) -> dict[str, Any]:
    execution = controller.dispatch(spec, location)
    execution["workload_id"] = spec["id"]
    execution["strategy"] = strategy
    db.insert_execution(execution)
    return execution


def prepare_spec(payload: WorkloadRequest) -> dict[str, Any]:
    if payload.workload_type not in WORKLOAD_TYPES:
        raise HTTPException(status_code=400, detail="Unknown workload type")
    if payload.size_class not in SIZE_CLASSES:
        raise HTTPException(status_code=400, detail="Unknown size class")
    try:
        return build_workload_spec(
            payload.workload_type,
            payload.size_class,
            payload.urgency,
            payload.seed,
            sample_id=payload.sample_id,
            upload_id=payload.upload_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.on_event("startup")
def startup() -> None:
    apply_edge_affinity()
    db.init_db()
    monitor.start()
    profile = load_profile()
    apply_local_load(profile["edge_cpu_target"], profile["edge_ram_target"])
    ENGINE.reload()
    controller.set_strategy(STATE["strategy"])


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "role": "edge"}


@app.get("/metrics")
def edge_metrics(_: None = Depends(require_token)) -> dict[str, Any]:
    snap = monitor.current()
    snap["role"] = "edge"
    return snap


@app.post("/execute")
def edge_execute(payload: WorkloadRequest, _: None = Depends(require_token)) -> dict[str, Any]:
    spec = prepare_spec(payload)
    return execute_local(spec, "EDGE")


@app.get("/api/session")
def session_state(request: Request) -> dict[str, Any]:
    auto = maybe_auto_login(request)
    state = public_auth_state(request)
    response = {
        **state,
        "strategy": STATE["strategy"],
        "network_mode": NETWORK_MODE,
        "metrics_mode": NODE_METRICS,
    }
    if auto:
        result = JSONResponse(response | {"authenticated": True})
        result.set_cookie(SESSION_COOKIE, auto, httponly=True, samesite="lax", max_age=12 * 60 * 60)
        return result
    return response


@app.post("/api/login")
def login(payload: LoginRequest, request: Request, response: Response) -> dict[str, Any]:
    if payload.token:
        if not tokens_match(payload.token):
            raise HTTPException(status_code=401, detail="Invalid token")
        session_id = create_session(None, "operator")
        response.set_cookie(SESSION_COOKIE, session_id, httponly=True, samesite="lax", max_age=12 * 60 * 60)
        return {"authenticated": True, "role": "operator"}
    if payload.username and payload.password:
        from backend.accounts import authenticate

        from backend.auth import demo_accounts_allowed

        if payload.username.strip().lower() == "operator" and not demo_accounts_allowed(request):
            raise HTTPException(status_code=403, detail="The demo operator account is only available on this computer.")
        user = authenticate(payload.username, payload.password)
        if not user or user["role"] not in {"operator", "admin"}:
            raise HTTPException(status_code=401, detail="Operator username or password is not correct.")
        session_id = create_session(int(user["id"]), user["role"])
        response.set_cookie(SESSION_COOKIE, session_id, httponly=True, samesite="lax", max_age=12 * 60 * 60)
        return {"authenticated": True, "role": user["role"], "user": user}
    raise HTTPException(status_code=401, detail="Invalid token")


class OperatorPasswordRequest(BaseModel):
    current_password: str
    new_password: str


@app.post("/api/operator/password")
def operator_password(payload: OperatorPasswordRequest, request: Request, _: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    from backend.accounts import change_password
    from backend.auth import current_session

    session = current_session(request)
    if not session or not session.get("user_id"):
        raise HTTPException(status_code=400, detail="Sign in with the operator username to change the password.")
    try:
        change_password(int(session["user_id"]), payload.current_password, payload.new_password)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"changed": True}


@app.post("/api/logout")
def logout(request: Request, response: Response) -> dict[str, Any]:
    drop_session(request.cookies.get(SESSION_COOKIE))
    response.delete_cookie(SESSION_COOKIE)
    return {"authenticated": False}


@app.get("/api/meta")
def meta(_: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    return {
        "workload_types": [{"id": key, "label": WORKLOAD_LABELS[key]} for key in WORKLOAD_TYPES],
        "size_classes": list(SIZE_CLASSES),
        "urgency_levels": list(URGENCY_LEVELS),
        "strategies": [{"id": key, "label": STRATEGY_LABELS[key]} for key in STRATEGIES],
        "strategy": STATE["strategy"],
        "require_confirmation": STATE["require_confirmation"],
        "network_mode": NETWORK_MODE,
        "metrics_mode": NODE_METRICS,
    }


@app.get("/api/status")
def status(_: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    edge = monitor.current()
    cloud = fetch_cloud_metrics()
    network = probe_cloud()
    return {
        "edge": edge,
        "cloud": cloud,
        "network": network,
        "strategy": STATE["strategy"],
        "require_confirmation": STATE["require_confirmation"],
        "load_profile": load_profile(),
        "ml": load_metrics(),
        "pending": db.pending_decisions(),
        "network_mode": NETWORK_MODE,
        "metrics_mode": NODE_METRICS,
    }


@app.get("/api/history")
def history(_: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    return {
        "edge": db.recent_measurements("edge", 60),
        "cloud": db.recent_measurements("cloud", 60),
        "network": db.recent_measurements("network", 60),
        "decisions": db.recent_decisions(40),
        "executions": db.recent_executions(40),
        "experiments": db.experiment_summary(),
        "strategy_comparison": db.experiment_strategy_summary(),
    }


@app.get("/api/experiments")
def experiments(_: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    return {
        "by_scenario": db.experiment_summary(),
        "by_strategy": db.experiment_strategy_summary(),
    }


@app.post("/api/strategy")
def set_strategy(payload: StrategyRequest, _: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    if payload.strategy not in STRATEGIES:
        raise HTTPException(status_code=400, detail="Unknown strategy")
    STATE["strategy"] = controller.set_strategy(payload.strategy)
    db.set_setting("strategy", payload.strategy)
    if payload.require_confirmation is not None:
        STATE["require_confirmation"] = bool(payload.require_confirmation)
        db.set_setting("require_confirmation", "1" if payload.require_confirmation else "0")
    return {"strategy": STATE["strategy"], "require_confirmation": STATE["require_confirmation"]}


@app.post("/api/network")
def set_network(payload: NetworkRequest, _: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    current = load_network_profile()
    update = payload.model_dump(exclude_none=True)
    current.update(update)
    if payload.preset:
        current["preset"] = payload.preset
    return save_network_profile(current)


@app.post("/api/load")
def set_load(payload: LoadRequest, _: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    profile = save_load_profile(payload.model_dump())
    apply_local_load(profile["edge_cpu_target"], profile["edge_ram_target"])
    try:
        get_client().post(
            f"{CLOUD_URL}/load",
            headers=auth_headers(),
            json={"cpu_target": profile["cloud_cpu_target"], "ram_target": profile["cloud_ram_target"]},
            timeout=2.5,
        )
    except Exception:
        pass
    return profile


@app.post("/api/features")
def collect_feature_snapshot(payload: WorkloadRequest, _: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    spec = prepare_spec(payload)
    snapshot = collector.collect(spec)
    return snapshot.as_dict()


@app.post("/api/decide")
def decide(payload: WorkloadRequest, _: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    spec = prepare_spec(payload)
    snapshot = collector.collect(spec)
    strategy = payload.strategy or STATE["strategy"]
    if strategy not in STRATEGIES:
        raise HTTPException(status_code=400, detail="Unknown strategy")
    recommendation = controller.recommend(snapshot.features, strategy)
    return {
        "workload": public_spec(spec),
        "features": snapshot.features,
        "edge": snapshot.edge,
        "cloud": snapshot.cloud,
        "network": snapshot.network,
        "strategy": strategy,
        "recommendation": recommendation,
    }


@app.post("/api/benchmark")
def benchmark(payload: WorkloadRequest, _: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    """Measure the same workload on Edge and Cloud. Used to label datasets and experiments."""
    spec = prepare_spec(payload)
    snapshot = collector.collect(spec)
    measured = benchmark_both(spec, int(snapshot.features["connectivity"]))
    return {
        "workload": public_spec(spec),
        "features": snapshot.features,
        "edge": snapshot.edge,
        "cloud_metrics": snapshot.cloud,
        "network": snapshot.network,
        "edge_run": measured["edge"],
        "cloud_run": measured["cloud"],
        "label": measured["label"],
    }


def place_workload(payload: WorkloadRequest) -> dict[str, Any]:
    spec = prepare_spec(payload)
    db.insert_workload(public_spec(spec))

    t0 = time.perf_counter()
    snapshot = collector.collect(spec)
    strategy = payload.strategy or STATE["strategy"]
    if strategy not in STRATEGIES:
        raise HTTPException(status_code=400, detail="Unknown strategy")
    recommendation = controller.recommend(snapshot.features, strategy)
    overhead_ms = (time.perf_counter() - t0) * 1000.0

    chosen = (payload.override_location or recommendation["location"]).upper()
    if chosen not in {"EDGE", "CLOUD"}:
        raise HTTPException(status_code=400, detail="Location must be EDGE or CLOUD")

    needs_confirm = STATE["require_confirmation"] if payload.confirm is None else payload.confirm
    decision_id = db.insert_decision(
        {
            "workload_id": spec["id"],
            "strategy": strategy,
            "recommended": recommendation["location"],
            "executed": None if needs_confirm else chosen,
            "explanation": recommendation["explanation"],
            "confidence": recommendation.get("confidence"),
            "features": snapshot.features,
            "status": "pending_confirmation" if needs_confirm else "executed",
            "override": int(bool(payload.override_location)),
            "decision_overhead_ms": round(overhead_ms, 3),
        }
    )

    execution = None
    if not needs_confirm:
        execution = dispatch(spec, chosen, strategy)
        db.update_decision(decision_id, executed=execution["location"], status="executed")

    return {
        "workload": public_spec(spec),
        "features": snapshot.features,
        "edge": snapshot.edge,
        "cloud": snapshot.cloud,
        "network": snapshot.network,
        "recommendation": recommendation,
        "decision_id": decision_id,
        "pending_confirmation": needs_confirm,
        "execution": execution,
        "decision_overhead_ms": round(overhead_ms, 3),
    }


@app.post("/api/workloads")
def submit_workload(payload: WorkloadRequest, _: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    return place_workload(payload)


@app.post("/api/decisions/{decision_id}/confirm")
def confirm_decision(decision_id: int, payload: ConfirmRequest, _: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    decision = db.get_decision(decision_id)
    if not decision:
        raise HTTPException(status_code=404, detail="Decision not found")
    if decision["status"] != "pending_confirmation":
        raise HTTPException(status_code=400, detail="Decision is not pending")
    location = (payload.location or decision["recommended"]).upper()
    extra = decision.get("workload_extra") or {}
    spec = build_workload_spec(
        decision["workload_type"],
        decision["size_class"],
        decision["urgency"],
        decision["payload_seed"],
        workload_id=decision["workload_id"],
        sample_id=extra.get("sample_id"),
        upload_id=extra.get("upload_id"),
    )
    execution = dispatch(spec, location, decision["strategy"])
    db.update_decision(
        decision_id,
        executed=execution["location"],
        status="executed",
        override=int(location != decision["recommended"]),
    )
    return {
        "decision_id": decision_id,
        "workload": public_spec(spec),
        "execution": execution,
        "recommended": decision["recommended"],
        "explanation": decision["explanation"],
        "confidence": decision["confidence"],
        "decision_overhead_ms": decision.get("decision_overhead_ms"),
    }


@app.get("/api/datasets")
def datasets(_: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    return {"datasets": list_datasets()}


@app.get("/api/samples")
def samples(workload_type: str | None = None, _: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    return {"samples": list_samples(workload_type)}


@app.get("/api/samples/{sample_id}/preview")
def sample_preview(sample_id: str, _: None = Depends(require_signed_in)) -> FileResponse:
    if sample_id.startswith("uav-mosaic-"):
        from backend.workloads import mosaic_preview_path

        parts = sample_id.split("-")
        try:
            count = int(parts[2])
            seed = int(parts[3]) if len(parts) > 3 else 0
        except (IndexError, ValueError) as exc:
            raise HTTPException(status_code=404, detail="Sample image not found") from exc
        return FileResponse(mosaic_preview_path(count, seed), media_type="image/jpeg")
    try:
        path = image_path_for_sample(sample_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Sample image not found") from exc
    media = "image/jpeg" if path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
    return FileResponse(path, media_type=media)


@app.post("/api/uploads")
async def upload_sample(
    workload_type: str = Form(...),
    file: UploadFile = File(...),
    _: None = Depends(require_dashboard_auth),
) -> dict[str, Any]:
    if workload_type not in WORKLOAD_TYPES:
        raise HTTPException(status_code=400, detail="Unknown workload type")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(content) > 8 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Upload is larger than 8 MB")
    if workload_type in {"W3", "W4"}:
        from backend.leaf_gate import require_leaf_workload
        from backend.uploads import validate_image

        try:
            validate_image(content)
            require_leaf_workload(workload_type, content)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    record = save_upload(file.filename or "upload.bin", content, workload_type)
    preview = None
    if workload_type in {"W3", "W4", "W6"}:
        preview = f"/api/uploads/{record['upload_id']}/preview"
    return {**record, "preview_url": preview}


@app.get("/api/uploads/{upload_id}/preview")
def upload_preview(upload_id: str, _: None = Depends(require_signed_in)) -> FileResponse:
    try:
        record, _content = load_upload(upload_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Upload not found") from exc
    return FileResponse(record["path"])


@app.post("/api/replay")
def replay_samples(payload: ReplayRequest, _: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    if payload.workload_type not in WORKLOAD_TYPES:
        raise HTTPException(status_code=400, detail="Unknown workload type")
    chosen = list_samples(payload.workload_type)[: payload.count]
    runs = []
    for index, sample in enumerate(chosen):
        request = WorkloadRequest(
            workload_type=payload.workload_type,
            size_class=payload.size_class,
            urgency=payload.urgency,
            seed=index + 1,
            sample_id=sample["id"],
            strategy=payload.strategy,
            confirm=False,
        )
        runs.append(submit_workload(request, None))
    return {"count": len(runs), "runs": runs}


@app.get("/api/ml/metrics")
def ml_metrics(_: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    return load_metrics()


@app.post("/api/farmer-advice")
def farmer_advice(payload: FarmerAdviceRequest, _: None = Depends(require_dashboard_auth)) -> dict[str, Any]:
    if payload.workload_type not in WORKLOAD_TYPES:
        raise HTTPException(status_code=400, detail="Unknown workload type")
    return advice_from_result(payload.workload_type, payload.result)


def _page_with_login(request: Request, filename: str) -> Response:
    return FileResponse(FRONTEND_DIR / filename)


@app.get("/manifest.json")
def manifest() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "manifest.json", media_type="application/manifest+json")


@app.get("/sw.js")
def service_worker() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "sw.js", media_type="application/javascript")


@app.get("/")
def dashboard(request: Request) -> Response:
    return _page_with_login(request, "index.html")


@app.get("/operator")
def operator_dashboard(request: Request) -> Response:
    return _page_with_login(request, "operator.html")


from backend.farm_routes import register_farm_routes

register_farm_routes(app, place_workload, WorkloadRequest)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


def main() -> None:
    import uvicorn

    apply_edge_affinity()
    uvicorn.run("backend.edge_app:app", host=EDGE_HOST, port=EDGE_PORT, reload=False)


if __name__ == "__main__":
    main()
