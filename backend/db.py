"""SQLite persistence for measurements, workloads, decisions and experiments."""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator

from backend.config import DB_PATH, ensure_directories

_LOCK = threading.Lock()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    ensure_directories()
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    with _LOCK:
        conn = _connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS measurements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                node TEXT NOT NULL,
                cpu REAL,
                ram REAL,
                latency_ms REAL,
                bandwidth_mbps REAL,
                connectivity INTEGER,
                extra_json TEXT
            );

            CREATE TABLE IF NOT EXISTS workloads (
                id TEXT PRIMARY KEY,
                ts TEXT NOT NULL,
                workload_type TEXT NOT NULL,
                size_class TEXT NOT NULL,
                size_kb REAL NOT NULL,
                urgency TEXT NOT NULL,
                deadline_ms REAL NOT NULL,
                payload_seed INTEGER NOT NULL,
                extra_json TEXT
            );

            CREATE TABLE IF NOT EXISTS decisions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                workload_id TEXT NOT NULL,
                strategy TEXT NOT NULL,
                recommended TEXT NOT NULL,
                executed TEXT,
                explanation TEXT,
                confidence REAL,
                features_json TEXT,
                status TEXT NOT NULL,
                override INTEGER DEFAULT 0,
                decision_overhead_ms REAL,
                FOREIGN KEY (workload_id) REFERENCES workloads(id)
            );

            CREATE TABLE IF NOT EXISTS executions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                workload_id TEXT NOT NULL,
                location TEXT NOT NULL,
                strategy TEXT NOT NULL,
                success INTEGER NOT NULL,
                processing_ms REAL,
                transfer_ms REAL,
                completion_ms REAL,
                data_transfer_bytes INTEGER,
                met_deadline INTEGER,
                result_json TEXT,
                error TEXT,
                FOREIGN KEY (workload_id) REFERENCES workloads(id)
            );

            CREATE TABLE IF NOT EXISTS experiments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                scenario TEXT NOT NULL,
                strategy TEXT NOT NULL,
                workload_id TEXT,
                location TEXT,
                completion_ms REAL,
                processing_ms REAL,
                data_transfer_bytes INTEGER,
                met_deadline INTEGER,
                edge_cpu REAL,
                cloud_cpu REAL,
                edge_ram REAL,
                cloud_ram REAL,
                decision_correct INTEGER,
                extra_json TEXT
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                display_name TEXT NOT NULL,
                role TEXT NOT NULL,
                language TEXT NOT NULL DEFAULT 'en',
                units TEXT NOT NULL DEFAULT 'metric',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                user_id INTEGER,
                role TEXT NOT NULL,
                expires_at REAL NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS farms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                location TEXT NOT NULL DEFAULT '',
                is_sample INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS fields (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farm_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                crop TEXT NOT NULL DEFAULT '',
                area_note TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (farm_id) REFERENCES farms(id)
            );

            CREATE TABLE IF NOT EXISTS field_thresholds (
                field_id INTEGER PRIMARY KEY,
                moisture_min REAL NOT NULL DEFAULT 0.18,
                temp_max REAL NOT NULL DEFAULT 35.0,
                humidity_max REAL NOT NULL DEFAULT 90.0,
                rain_watch_mm REAL,
                FOREIGN KEY (field_id) REFERENCES fields(id)
            );

            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                field_id INTEGER NOT NULL,
                ts TEXT NOT NULL,
                moisture REAL,
                temperature REAL,
                humidity REAL,
                rainfall REAL,
                source TEXT NOT NULL,
                is_sample INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (field_id) REFERENCES fields(id)
            );

            CREATE TABLE IF NOT EXISTS farm_checks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                field_id INTEGER,
                ts TEXT NOT NULL,
                question TEXT NOT NULL,
                workload_type TEXT NOT NULL,
                sample_data INTEGER NOT NULL DEFAULT 0,
                ran_on TEXT,
                completion_ms REAL,
                advice_json TEXT,
                result_json TEXT,
                decision_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS farm_alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                field_id INTEGER,
                ts TEXT NOT NULL,
                level TEXT NOT NULL,
                code TEXT NOT NULL,
                message TEXT NOT NULL,
                handled INTEGER NOT NULL DEFAULT 0,
                check_id INTEGER,
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                field_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (field_id) REFERENCES fields(id)
            );
            """
        )
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(experiments)").fetchall()}
        if "edge_ram" not in columns:
            conn.execute("ALTER TABLE experiments ADD COLUMN edge_ram REAL")
        if "cloud_ram" not in columns:
            conn.execute("ALTER TABLE experiments ADD COLUMN cloud_ram REAL")
    from backend.accounts import ensure_demo_users

    ensure_demo_users()


def set_setting(key: str, value: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, value),
        )


def get_setting(key: str, default: str | None = None) -> str | None:
    with get_conn() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def insert_measurement(node: str, metrics: dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO measurements(ts, node, cpu, ram, latency_ms, bandwidth_mbps, connectivity, extra_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                utc_now(),
                node,
                metrics.get("cpu"),
                metrics.get("ram"),
                metrics.get("latency_ms"),
                metrics.get("bandwidth_mbps"),
                metrics.get("connectivity"),
                json.dumps(metrics),
            ),
        )


def insert_workload(record: dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO workloads(id, ts, workload_type, size_class, size_kb, urgency, deadline_ms, payload_seed, extra_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["id"],
                record.get("ts", utc_now()),
                record["workload_type"],
                record["size_class"],
                record["size_kb"],
                record["urgency"],
                record["deadline_ms"],
                record["payload_seed"],
                json.dumps(record),
            ),
        )


def insert_decision(record: dict[str, Any]) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO decisions(ts, workload_id, strategy, recommended, executed, explanation, confidence, features_json, status, override, decision_overhead_ms)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                utc_now(),
                record["workload_id"],
                record["strategy"],
                record["recommended"],
                record.get("executed"),
                record.get("explanation"),
                record.get("confidence"),
                json.dumps(record.get("features") or {}),
                record.get("status", "recommended"),
                int(record.get("override", 0)),
                record.get("decision_overhead_ms"),
            ),
        )
        return int(cur.lastrowid)


def update_decision(decision_id: int, **fields: Any) -> None:
    if not fields:
        return
    assignments = ", ".join(f"{key}=?" for key in fields)
    values = list(fields.values()) + [decision_id]
    with get_conn() as conn:
        conn.execute(f"UPDATE decisions SET {assignments} WHERE id=?", values)


def insert_execution(record: dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO executions(ts, workload_id, location, strategy, success, processing_ms, transfer_ms, completion_ms, data_transfer_bytes, met_deadline, result_json, error)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                utc_now(),
                record["workload_id"],
                record["location"],
                record["strategy"],
                int(record.get("success", 0)),
                record.get("processing_ms"),
                record.get("transfer_ms"),
                record.get("completion_ms"),
                record.get("data_transfer_bytes"),
                int(record.get("met_deadline", 0)),
                json.dumps(record.get("result") or {}),
                record.get("error"),
            ),
        )


def insert_experiment_row(record: dict[str, Any]) -> None:
    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO experiments(ts, scenario, strategy, workload_id, location, completion_ms, processing_ms, data_transfer_bytes, met_deadline, edge_cpu, cloud_cpu, edge_ram, cloud_ram, decision_correct, extra_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                utc_now(),
                record["scenario"],
                record["strategy"],
                record.get("workload_id"),
                record.get("location"),
                record.get("completion_ms"),
                record.get("processing_ms"),
                record.get("data_transfer_bytes"),
                record.get("met_deadline"),
                record.get("edge_cpu"),
                record.get("cloud_cpu"),
                record.get("edge_ram"),
                record.get("cloud_ram"),
                record.get("decision_correct"),
                json.dumps(record),
            ),
        )


def recent_measurements(node: str, limit: int = 60) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM measurements WHERE node=? ORDER BY id DESC LIMIT ?",
            (node, limit),
        ).fetchall()
    return [dict(row) for row in reversed(rows)]


def recent_decisions(limit: int = 40) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT d.*, w.workload_type, w.size_class, w.size_kb, w.urgency, w.deadline_ms
            FROM decisions d
            JOIN workloads w ON w.id = d.workload_id
            ORDER BY d.id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    results = []
    for row in rows:
        item = dict(row)
        item["features"] = json.loads(item.pop("features_json") or "{}")
        results.append(item)
    return results


def pending_decisions() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT d.*, w.workload_type, w.size_class, w.size_kb, w.urgency, w.deadline_ms, w.payload_seed
            FROM decisions d
            JOIN workloads w ON w.id = d.workload_id
            WHERE d.status='pending_confirmation'
            ORDER BY d.id ASC
            """
        ).fetchall()
    results = []
    for row in rows:
        item = dict(row)
        item["features"] = json.loads(item.pop("features_json") or "{}")
        results.append(item)
    return results


def get_decision(decision_id: int) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT d.*, w.workload_type, w.size_class, w.size_kb, w.urgency, w.deadline_ms, w.payload_seed, w.extra_json AS workload_extra_json
            FROM decisions d
            JOIN workloads w ON w.id = d.workload_id
            WHERE d.id=?
            """,
            (decision_id,),
        ).fetchone()
    if not row:
        return None
    item = dict(row)
    item["features"] = json.loads(item.pop("features_json") or "{}")
    item["workload_extra"] = json.loads(item.pop("workload_extra_json") or "{}")
    return item


def recent_executions(limit: int = 40) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM executions ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    results = []
    for row in rows:
        item = dict(row)
        item["result"] = json.loads(item.pop("result_json") or "{}")
        results.append(item)
    return results


def clear_experiments() -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM experiments")


def experiment_strategy_summary() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT strategy,
                   COUNT(*) AS runs,
                   AVG(completion_ms) AS avg_completion_ms,
                   AVG(processing_ms) AS avg_processing_ms,
                   AVG(data_transfer_bytes) AS avg_transfer_bytes,
                   AVG(met_deadline) AS deadline_rate,
                   AVG(edge_cpu) AS avg_edge_cpu,
                   AVG(cloud_cpu) AS avg_cloud_cpu,
                   AVG(edge_ram) AS avg_edge_ram,
                   AVG(cloud_ram) AS avg_cloud_ram,
                   AVG(decision_correct) AS decision_accuracy
            FROM experiments
            GROUP BY strategy
            ORDER BY strategy
            """
        ).fetchall()
    return [dict(row) for row in rows]


def experiment_summary() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT scenario, strategy,
                   COUNT(*) AS runs,
                   AVG(completion_ms) AS avg_completion_ms,
                   AVG(processing_ms) AS avg_processing_ms,
                   AVG(data_transfer_bytes) AS avg_transfer_bytes,
                   AVG(met_deadline) AS deadline_rate,
                   AVG(edge_cpu) AS avg_edge_cpu,
                   AVG(cloud_cpu) AS avg_cloud_cpu,
                   AVG(edge_ram) AS avg_edge_ram,
                   AVG(cloud_ram) AS avg_cloud_ram,
                   AVG(decision_correct) AS decision_accuracy
            FROM experiments
            GROUP BY scenario, strategy
            ORDER BY scenario, strategy
            """
        ).fetchall()
    return [dict(row) for row in rows]


def latest_execution_for(workload_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM executions WHERE workload_id=? ORDER BY id DESC LIMIT 1",
            (workload_id,),
        ).fetchone()
    if not row:
        return None
    item = dict(row)
    item["result"] = json.loads(item.pop("result_json") or "{}")
    return item
