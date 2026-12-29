"""Cloud worker FastAPI service.

The worker receives the actual workload payload from the Edge node, executes it,
and returns the measured processing time. It does not regenerate farm data.
"""

from __future__ import annotations

import os
import time
from typing import Any

from fastapi import Depends, FastAPI, File, Form, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

from backend.auth import require_token
from backend.config import CLOUD_HOST, CLOUD_PORT, CORS_ORIGINS, ensure_directories, require_api_token
from backend.load import apply_local_load, stop_local_load
from backend.monitor import ResourceMonitor
from backend.workloads import execute_payload

ensure_directories()
require_api_token()

app = FastAPI(title="EdgeCloud Manager Cloud Worker", version="2.0.0")
if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type"],
    )

monitor = ResourceMonitor("cloud")


class LoadRequest(BaseModel):
    cpu_target: int = Field(default=0, ge=0, le=95)
    ram_target: int = Field(default=0, ge=0, le=90)


@app.on_event("startup")
def startup() -> None:
    monitor.start()


@app.on_event("shutdown")
def shutdown() -> None:
    stop_local_load()
    monitor.stop()


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "role": "cloud", "pid": os.getpid()}


@app.get("/metrics")
def metrics(_: None = Depends(require_token)) -> dict[str, Any]:
    snap = monitor.current()
    snap["role"] = "cloud"
    return snap


@app.get("/probe/bytes")
def probe_bytes(
    size: int = Query(default=65536, ge=1024, le=2_000_000),
    _: None = Depends(require_token),
) -> Response:
    return Response(content=os.urandom(size), media_type="application/octet-stream")


@app.post("/execute")
async def execute(
    workload_id: str = Form(...),
    workload_type: str = Form(...),
    size_class: str = Form(default="medium"),
    deadline_ms: float = Form(default=2000),
    payload: UploadFile = File(...),
    _: None = Depends(require_token),
) -> dict[str, Any]:
    raw = await payload.read()
    started = time.perf_counter()
    result = execute_payload(workload_type, raw, passes=1)
    processing_ms = (time.perf_counter() - started) * 1000.0
    return {
        "success": True,
        "location": "CLOUD",
        "workload_id": workload_id,
        "size_class": size_class,
        "deadline_ms": deadline_ms,
        "processing_ms": round(processing_ms, 3),
        "received_bytes": len(raw),
        "result": result,
        "metrics": monitor.current(),
    }


@app.post("/load")
def set_load(payload: LoadRequest, _: None = Depends(require_token)) -> dict[str, Any]:
    applied = apply_local_load(payload.cpu_target, payload.ram_target)
    return {"role": "cloud", "applied": applied}


def main() -> None:
    import uvicorn

    uvicorn.run("backend.cloud_app:app", host=CLOUD_HOST, port=CLOUD_PORT, reload=False)


if __name__ == "__main__":
    main()
