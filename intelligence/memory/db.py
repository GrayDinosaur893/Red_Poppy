"""SQLite persistence + append-only JSONL event log for Red Poppy Intelligence Engine."""
import json
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DATA_DIR / "intelligence.db"
EVENTS_JSONL = DATA_DIR / "events.jsonl"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS projects (
    project_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'PLANNED',
    version INTEGER NOT NULL DEFAULT 1,
    description TEXT DEFAULT '',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    frozen_snapshot_json TEXT
);

CREATE TABLE IF NOT EXISTS reference_registry (
    ref_id TEXT PRIMARY KEY,
    asset_id TEXT NOT NULL,
    category TEXT NOT NULL,
    view_angle TEXT NOT NULL,
    file_path TEXT NOT NULL,
    resolution TEXT,
    lighting TEXT,
    pose TEXT,
    source TEXT NOT NULL,
    approval_status TEXT NOT NULL DEFAULT 'unverified',
    version TEXT NOT NULL DEFAULT '1.0.0',
    tolerance_json TEXT,
    eval_dimensions_json TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS renders (
    render_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    scene_id TEXT NOT NULL,
    asset_id TEXT,
    ref_id TEXT,
    file_path TEXT NOT NULL,
    config_version TEXT NOT NULL,
    config_json TEXT,
    metrics_json TEXT,
    perf_json TEXT,
    status TEXT NOT NULL,
    compatibility_status TEXT NOT NULL DEFAULT 'COMPATIBLE',
    comparison_image_path TEXT,
    heatmap_path TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS defects (
    defect_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    scene_id TEXT NOT NULL,
    render_id TEXT,
    asset_id TEXT,
    category TEXT NOT NULL,
    description TEXT NOT NULL,
    severity TEXT NOT NULL,
    measured_value REAL,
    expected_value REAL,
    threshold REAL,
    diff_value REAL,
    confidence REAL NOT NULL,
    evidence_path TEXT,
    location TEXT,
    possible_causes_json TEXT,
    first_detected_version TEXT NOT NULL,
    status TEXT NOT NULL,
    resolution_history_json TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS diagnoses (
    diagnosis_id TEXT PRIMARY KEY,
    defect_id TEXT NOT NULL,
    hypothesis TEXT NOT NULL,
    supporting_evidence_json TEXT,
    contradicting_evidence_json TEXT,
    confidence REAL NOT NULL,
    files_involved_json TEXT,
    recommended_test TEXT,
    is_proven INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS performance_samples (
    sample_id INTEGER PRIMARY KEY AUTOINCREMENT,
    render_id TEXT NOT NULL,
    ts REAL NOT NULL,
    ram_used_mb REAL,
    ram_pct REAL,
    cpu_pct REAL,
    vram_used_mb REAL,
    vram_total_mb REAL,
    gpu_util_pct REAL,
    gpu_temp_c REAL
);

CREATE TABLE IF NOT EXISTS experiments (
    experiment_id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    problem TEXT NOT NULL,
    baseline_config_json TEXT,
    candidate_name TEXT NOT NULL,
    candidate_config_json TEXT,
    quality_delta REAL,
    render_time_delta_pct REAL,
    vram_delta_mb REAL,
    complexity TEXT,
    risk TEXT,
    pareto_optimal INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL,
    notes TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS global_knowledge (
    knowledge_id TEXT PRIMARY KEY,
    pattern_key TEXT NOT NULL,
    category TEXT NOT NULL,
    problem_summary TEXT NOT NULL,
    recommended_solution TEXT NOT NULL,
    failed_approaches_json TEXT,
    conditions_json TEXT,
    evidence_projects_json TEXT,
    confidence_status TEXT NOT NULL DEFAULT 'Observed',
    success_count INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT,
    scene_id TEXT,
    render_id TEXT,
    config_version TEXT,
    category TEXT NOT NULL,
    severity TEXT NOT NULL,
    message TEXT NOT NULL,
    payload_json TEXT,
    created_at TEXT NOT NULL
);
"""


def get_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db(db_path: Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.executescript(SCHEMA_SQL)


def log_event(
    category: str,
    message: str,
    severity: str = "Informational",
    project_id: str | None = None,
    scene_id: str | None = None,
    render_id: str | None = None,
    config_version: str | None = None,
    payload: dict | None = None,
    db_path: Path = DB_PATH,
) -> dict:
    """Append-only event recorder (SQLite + portable JSONL)."""
    init_db(db_path)
    ts = now_iso()
    rec = {
        "project_id": project_id,
        "scene_id": scene_id,
        "render_id": render_id,
        "config_version": config_version,
        "category": category,
        "severity": severity,
        "message": message,
        "payload": payload or {},
        "created_at": ts,
    }
    with get_conn(db_path) as conn:
        conn.execute(
            """INSERT INTO events (project_id, scene_id, render_id, config_version, category, severity, message, payload_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (project_id, scene_id, render_id, config_version, category, severity, message, json.dumps(payload or {}), ts),
        )
    EVENTS_JSONL.parent.mkdir(parents=True, exist_ok=True)
    with EVENTS_JSONL.open("a", encoding="utf8") as f:
        f.write(json.dumps(rec) + "\n")
    return rec
