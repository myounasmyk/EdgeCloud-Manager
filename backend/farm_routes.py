"""Farmer product APIs. Checks still run through the existing placement engine."""

from __future__ import annotations

import json
from typing import Any, Callable

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel, Field

from backend.accounts import (
    DEMO_FARMER_USERNAME,
    authenticate,
    change_password,
    create_session,
    create_user,
    new_device_token,
    update_profile,
)
from backend.auth import SESSION_COOKIE, demo_accounts_allowed, drop_session, require_farmer
from backend.datasets import list_samples, load_upload
from backend.csv_import import TEMPLATE_CSV, parse_readings_csv
from backend.datasets import save_upload
from backend.farmer_advice import advice_from_result
from backend import farm_store
from backend.leaf_gate import LEAF_PHOTO_REQUIRED, require_leaf_workload
from backend.uploads import validate_csv_bytes, validate_image

QUESTION_WORKLOAD = {
    "water": "W2",
    "weather": "W1",
    "sick": "W4",
    "photo": "W3",
    "above": "W6",
    "farm": "W5",
}


class SignupRequest(BaseModel):
    username: str
    password: str
    display_name: str = ""


class AccountLoginRequest(BaseModel):
    username: str
    password: str


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str


class ProfileRequest(BaseModel):
    display_name: str | None = None
    language: str | None = None
    units: str | None = None


class FarmRequest(BaseModel):
    name: str
    location: str = ""


class FieldRequest(BaseModel):
    name: str
    crop: str = ""
    area_note: str = ""


class ReadingRequest(BaseModel):
    field_id: int
    moisture: float | None = None
    temperature: float | None = None
    humidity: float | None = None
    rainfall: float | None = None
    time: str | None = None


class ThresholdRequest(BaseModel):
    moisture_min: float | None = None
    temp_max: float | None = None
    humidity_max: float | None = None
    rain_watch_mm: float | None = None


class CheckRequest(BaseModel):
    field_id: int
    question: str
    upload_id: str | None = None
    sample_id: str | None = None
    use_sample: bool = False
    latest_only: bool = False


class DeviceRequest(BaseModel):
    field_id: int
    name: str = "Sensor"


class SensorReadingRequest(BaseModel):
    moisture: float | None = None
    temperature: float | None = None
    humidity: float | None = None
    rainfall: float | None = None
    time: str | None = None
    field_id: int | None = None


def _set_session(response: Response, user: dict[str, Any]) -> None:
    session_id = create_session(int(user["id"]), user["role"])
    response.set_cookie(SESSION_COOKIE, session_id, httponly=True, samesite="lax", max_age=12 * 60 * 60)


def register_farm_routes(app: FastAPI, place_workload: Callable, workload_request_cls: type) -> None:
    @app.post("/api/auth/signup")
    def signup(payload: SignupRequest, response: Response) -> dict[str, Any]:
        try:
            user = create_user(payload.username, payload.password, payload.display_name or payload.username, "farmer")
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        _set_session(response, user)
        return {"user": user, "needs_setup": True}

    @app.get("/api/auth/options")
    def auth_options(request: Request) -> dict[str, Any]:
        return {"demo_available": demo_accounts_allowed(request)}

    @app.post("/api/auth/login")
    def account_login(payload: AccountLoginRequest, request: Request, response: Response) -> dict[str, Any]:
        if payload.username.strip().lower() in {"demo", "operator"} and not demo_accounts_allowed(request):
            raise HTTPException(status_code=403, detail="Demo accounts are only available on this computer.")
        user = authenticate(payload.username, payload.password)
        if not user:
            raise HTTPException(status_code=401, detail="Username or password is not correct.")
        _set_session(response, user)
        farm = farm_store.get_farm_for_user(int(user["id"])) if user["role"] == "farmer" else None
        return {"user": user, "needs_setup": user["role"] == "farmer" and (farm is None or not farm["fields"])}

    @app.post("/api/auth/demo")
    def demo_login(request: Request, response: Response) -> dict[str, Any]:
        if not demo_accounts_allowed(request):
            raise HTTPException(status_code=403, detail="The demo farm is only available on this computer.")
        user = authenticate(DEMO_FARMER_USERNAME, "demo-farm")
        if not user:
            raise HTTPException(status_code=500, detail="Demo account is not ready.")
        _set_session(response, user)
        return {"user": user, "needs_setup": False, "sample_data": True}

    @app.post("/api/auth/password")
    def update_password(payload: PasswordChangeRequest, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        try:
            change_password(int(user["id"]), payload.current_password, payload.new_password)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"changed": True}

    @app.post("/api/auth/logout")
    def account_logout(request: Request, response: Response) -> dict[str, Any]:
        drop_session(request.cookies.get(SESSION_COOKIE))
        response.delete_cookie(SESSION_COOKIE)
        return {"authenticated": False}

    @app.get("/api/auth/me")
    def me(user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        farm = farm_store.get_farm_for_user(int(user["id"]))
        return {
            "user": user,
            "needs_setup": farm is None or not farm["fields"],
            "sample_data": bool(farm and farm.get("is_sample")),
        }

    @app.post("/api/farm/profile")
    def profile(payload: ProfileRequest, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        try:
            return {"user": update_profile(int(user["id"]), payload.display_name, payload.language, payload.units)}
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/farm/home")
    def home(user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        return farm_store.home_overview(int(user["id"]))

    @app.post("/api/farm")
    def save_farm(payload: FarmRequest, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        try:
            return farm_store.save_farm(int(user["id"]), payload.name, payload.location)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/farm/fields")
    def create_field(payload: FieldRequest, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        try:
            return farm_store.add_field(int(user["id"]), payload.name, payload.crop, payload.area_note)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/farm/fields/{field_id}")
    def edit_field(field_id: int, payload: FieldRequest, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        try:
            return farm_store.update_field(int(user["id"]), field_id, payload.name, payload.crop, payload.area_note)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/farm/fields/{field_id}/delete")
    def remove_field(field_id: int, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        try:
            farm_store.delete_field(int(user["id"]), field_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"deleted": True}

    @app.get("/api/farm/fields/{field_id}")
    def field_detail(field_id: int, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        field = farm_store.get_field(int(user["id"]), field_id)
        if not field:
            raise HTTPException(status_code=404, detail="Field not found.")
        return {
            "field": field,
            "readings": farm_store.list_readings(int(user["id"]), field_id),
            "checks": farm_store.list_checks(int(user["id"]), field_id),
            "thresholds": farm_store.get_thresholds(int(user["id"]), field_id),
        }

    @app.post("/api/farm/fields/{field_id}/thresholds")
    def thresholds(field_id: int, payload: ThresholdRequest, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        try:
            return farm_store.save_thresholds(int(user["id"]), field_id, payload.model_dump(exclude_none=True))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/farm/readings")
    def typed_reading(payload: ReadingRequest, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        try:
            return farm_store.add_reading(
                int(user["id"]),
                payload.field_id,
                moisture=payload.moisture,
                temperature=payload.temperature,
                humidity=payload.humidity,
                rainfall=payload.rainfall,
                ts=payload.time,
                source="typed",
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/farm/samples")
    def farm_samples(
        question: str,
        field_id: int | None = None,
        user: dict[str, Any] = Depends(require_farmer),
    ) -> dict[str, Any]:
        workload = QUESTION_WORKLOAD.get(question)
        if workload not in {"W3", "W4", "W6"}:
            return {"samples": []}
        samples = list_samples(workload)
        if workload in {"W3", "W4"} and field_id is not None:
            field = farm_store.get_field(int(user["id"]), field_id)
            if not field:
                raise HTTPException(status_code=404, detail="Field not found.")
            family = farm_store.leaf_crop_family(field.get("crop"))
            if not family:
                return {"samples": [], "leaf_available": False, "detail": farm_store.LEAF_UNAVAILABLE}
            samples = [item for item in samples if str(item.get("label") or "").startswith(family)]
        return {"samples": samples[:8], "leaf_available": True}

    @app.get("/api/farm/csv-template")
    def csv_template(_: dict[str, Any] = Depends(require_farmer)) -> PlainTextResponse:
        return PlainTextResponse(TEMPLATE_CSV, media_type="text/csv", headers={"Content-Disposition": "attachment; filename=farm-readings-template.csv"})

    @app.post("/api/farm/readings/import")
    async def import_readings(
        field_id: int = Form(...),
        file: UploadFile = File(...),
        user: dict[str, Any] = Depends(require_farmer),
    ) -> dict[str, Any]:
        content = await file.read()
        try:
            validate_csv_bytes(content)
            parsed = parse_readings_csv(content)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        saved = []
        farm = farm_store.get_farm_for_user(int(user["id"]))
        fields_by_name = {item["name"].strip().lower(): item for item in (farm["fields"] if farm else [])}
        for row in parsed["rows"]:
            target_id = field_id
            if row.get("field"):
                match = fields_by_name.get(row["field"].strip().lower())
                if not match:
                    parsed["errors"].append(f"Unknown field name '{row['field']}'.")
                    continue
                target_id = int(match["id"])
            saved.append(
                farm_store.add_reading(
                    int(user["id"]),
                    target_id,
                    moisture=row["moisture"],
                    temperature=row["temperature"],
                    humidity=row["humidity"],
                    rainfall=row["rainfall"],
                    ts=row["time"] or None,
                    source="csv",
                )
            )
        return {"saved": len(saved), "errors": parsed["errors"]}

    @app.post("/api/farm/photos")
    async def upload_photo(
        field_id: int = Form(...),
        question: str = Form(...),
        file: UploadFile = File(...),
        user: dict[str, Any] = Depends(require_farmer),
    ) -> dict[str, Any]:
        field = farm_store.get_field(int(user["id"]), field_id)
        if not field:
            raise HTTPException(status_code=404, detail="Field not found.")
        workload = QUESTION_WORKLOAD.get(question)
        if workload not in {"W3", "W4", "W6"}:
            raise HTTPException(status_code=400, detail="Photos are used for leaf and field pictures.")
        if question in {"sick", "photo"} and not farm_store.leaf_crop_family(field.get("crop")):
            raise HTTPException(status_code=400, detail=farm_store.LEAF_UNAVAILABLE)
        content = await file.read()
        try:
            validate_image(content)
            require_leaf_workload(workload, content)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        record = save_upload(file.filename or "photo.jpg", content, workload)
        return {**record, "preview_url": f"/api/uploads/{record['upload_id']}/preview"}

    @app.post("/api/farm/checks")
    def run_check(payload: CheckRequest, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        field = farm_store.get_field(int(user["id"]), payload.field_id)
        if not field:
            raise HTTPException(status_code=404, detail="Field not found.")
        workload = QUESTION_WORKLOAD.get(payload.question)
        if not workload:
            raise HTTPException(status_code=400, detail="Unknown farm question.")
        if payload.question in {"sick", "photo"} and not farm_store.leaf_crop_family(field.get("crop")):
            farm_store.resolve_kind(int(user["id"]), payload.field_id, "leaf")
            raise HTTPException(status_code=400, detail=farm_store.LEAF_UNAVAILABLE)
        if payload.question in {"sick", "photo"} and payload.sample_id:
            family = farm_store.leaf_crop_family(field.get("crop"))
            sample = next((item for item in list_samples(workload) if item["id"] == payload.sample_id), None)
            if family and sample and not str(sample.get("label") or "").startswith(family):
                raise HTTPException(status_code=400, detail="Choose a sample photo that matches this field's crop.")
        sample_data = bool(payload.use_sample or field.get("farm_is_sample"))
        upload_id = payload.upload_id
        if workload in {"W1", "W2", "W5"} and not upload_id and not payload.use_sample:
            try:
                csv_bytes = farm_store.readings_as_csv(
                    int(user["id"]), payload.field_id, workload, latest_only=payload.latest_only
                )
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            record = save_upload(f"field-{payload.field_id}-{workload}.csv", csv_bytes, workload)
            upload_id = record["upload_id"]
            readings = farm_store.list_readings(int(user["id"]), payload.field_id, 5)
            sample_data = bool(readings and all(item.get("is_sample") for item in readings))
        if workload in {"W3", "W4", "W6"} and not upload_id and not payload.use_sample:
            raise HTTPException(status_code=400, detail="Take or choose a photo first, or use sample photos for a demonstration.")
        if workload in {"W3", "W4"} and upload_id and not payload.use_sample:
            try:
                _record, raw = load_upload(upload_id)
                require_leaf_workload(workload, raw)
            except FileNotFoundError as exc:
                raise HTTPException(status_code=400, detail="Photo upload not found.") from exc
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc) or LEAF_PHOTO_REQUIRED) from exc
        request = workload_request_cls(
            workload_type=workload,
            size_class="small" if workload in {"W1", "W2"} else "medium",
            urgency="high" if workload == "W2" else "medium",
            upload_id=None if payload.use_sample else upload_id,
            sample_id=payload.sample_id if payload.use_sample or payload.sample_id else None,
            strategy="ml_based",
            confirm=False,
        )
        placed = place_workload(request)
        execution = placed.get("execution") or {}
        result = execution.get("result") or {}
        advice = advice_from_result(workload, result)
        check = farm_store.save_check(
            {
                "user_id": int(user["id"]),
                "field_id": payload.field_id,
                "question": payload.question,
                "workload_type": workload,
                "sample_data": sample_data or payload.use_sample,
                "ran_on": execution.get("location"),
                "completion_ms": execution.get("completion_ms"),
                "advice_json": json.dumps(advice),
                "result_json": json.dumps(result),
                "decision_id": placed.get("decision_id"),
            }
        )
        farm_store.apply_check_alerts(int(user["id"]), field, advice, check["id"])
        return {
            "check": check,
            "advice": advice,
            "result": result,
            "sample_data": bool(check["sample_data"]),
            "ran_on": execution.get("location"),
            "completion_ms": execution.get("completion_ms"),
            "preview_url": (placed.get("workload") or {}).get("preview_url"),
        }

    @app.get("/api/farm/history")
    def history(field_id: int | None = None, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        return {"checks": farm_store.list_checks(int(user["id"]), field_id)}

    @app.get("/api/farm/alerts")
    def alerts(user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        return {"alerts": farm_store.list_alerts(int(user["id"]), include_handled=True)}

    @app.post("/api/farm/alerts/{alert_id}/handled")
    def handle_alert(alert_id: int, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        try:
            return farm_store.mark_alert_handled(int(user["id"]), alert_id)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/farm/fields/{field_id}/report")
    def field_report(field_id: int, user: dict[str, Any] = Depends(require_farmer)) -> HTMLResponse:
        field = farm_store.get_field(int(user["id"]), field_id)
        if not field:
            raise HTTPException(status_code=404, detail="Field not found.")
        readings = farm_store.list_readings(int(user["id"]), field_id, 30)
        checks = farm_store.list_checks(int(user["id"]), field_id, 20)
        rows = "".join(
            f"<tr><td>{item['ts']}</td><td>{item.get('moisture') or ''}</td><td>{item.get('temperature') or ''}</td>"
            f"<td>{item.get('humidity') or ''}</td><td>{item.get('rainfall') or ''}</td>"
            f"<td>{'Sample' if item.get('is_sample') else 'Your data'}</td></tr>"
            for item in readings
        )
        check_rows = "".join(
            f"<tr><td>{item['ts']}</td><td>{item['question']}</td><td>{item.get('ran_on') or ''}</td>"
            f"<td>{'Sample' if item.get('sample_data') else 'Your data'}</td></tr>"
            for item in checks
        )
        html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{field['name']} report</title>
        <style>body{{font-family:sans-serif;padding:24px}} table{{border-collapse:collapse;width:100%}}
        td,th{{border:1px solid #ccc;padding:6px;text-align:left}}</style></head><body>
        <h1>{field['name']}</h1><p>Crop: {field.get('crop') or 'not set'}</p>
        <p>Print this page or save it as a PDF from the browser.</p>
        <h2>Recent readings</h2><table><tr><th>Time</th><th>Moisture</th><th>Temperature</th><th>Humidity</th><th>Rain</th><th>Source</th></tr>{rows}</table>
        <h2>Past checks</h2><table><tr><th>Time</th><th>Question</th><th>Ran on</th><th>Source</th></tr>{check_rows}</table>
        </body></html>"""
        return HTMLResponse(html)

    @app.post("/api/farm/devices")
    def add_device(payload: DeviceRequest, user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        token, token_hash = new_device_token()
        try:
            device = farm_store.create_device(int(user["id"]), payload.field_id, payload.name, token_hash)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {**device, "token": token, "note": "Copy this token now. It is not shown again."}

    @app.get("/api/farm/devices")
    def devices(user: dict[str, Any] = Depends(require_farmer)) -> dict[str, Any]:
        return {"devices": farm_store.list_devices(int(user["id"]))}

    @app.post("/api/sensor/readings")
    def sensor_reading(
        payload: SensorReadingRequest,
        authorization: str | None = Header(default=None),
        x_device_token: str | None = Header(default=None),
    ) -> dict[str, Any]:
        token = x_device_token
        if not token and authorization and authorization.lower().startswith("bearer "):
            token = authorization.split(" ", 1)[1].strip()
        if not token:
            raise HTTPException(status_code=401, detail="Device token required")
        device = farm_store.device_from_token(token)
        if not device:
            raise HTTPException(status_code=401, detail="Unknown device token")
        field_id = payload.field_id or int(device["field_id"])
        if int(field_id) != int(device["field_id"]):
            raise HTTPException(status_code=403, detail="This device can only send readings for its own field")
        try:
            reading = farm_store.add_reading(
                int(device["user_id"]),
                field_id,
                moisture=payload.moisture,
                temperature=payload.temperature,
                humidity=payload.humidity,
                rainfall=payload.rainfall,
                ts=payload.time,
                source="sensor",
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"saved": True, "reading_id": reading["id"]}
