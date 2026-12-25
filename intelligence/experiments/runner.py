"""Controlled Reproducible Experiment Tracker with Rollback Metadata."""
import json
from pathlib import Path

from intelligence.memory.db import DB_PATH, get_conn, init_db, log_event, new_id, now_iso
from intelligence.solutions.tradeoff import mark_pareto_optimal


def record_experiments(
    project_id: str,
    problem: str,
    baseline_config: dict,
    candidates: list[dict],
    status: str = "Tested",
    notes: str = "",
    db_path: Path = DB_PATH,
) -> list[dict]:
    init_db(db_path)
    ranked = mark_pareto_optimal([dict(c) for c in candidates])
    out = []
    ts = now_iso()
    for c in ranked:
        eid = new_id("exp")
        rec = {
            "experiment_id": eid,
            "project_id": project_id,
            "problem": problem,
            "baseline_config_json": json.dumps(baseline_config),
            "candidate_name": c["name"],
            "candidate_config_json": json.dumps(c["config"]),
            "quality_delta": float(c["quality_delta"]),
            "render_time_delta_pct": float(c["render_time_delta_pct"]),
            "vram_delta_mb": float(c["vram_delta_mb"]),
            "complexity": c.get("complexity", "Medium"),
            "risk": c.get("risk", "Low"),
            "pareto_optimal": 1 if c["pareto_optimal"] else 0,
            "status": status,
            "notes": notes,
            "created_at": ts,
        }
        with get_conn(db_path) as conn:
            conn.execute(
                """INSERT INTO experiments (experiment_id, project_id, problem, baseline_config_json,
                   candidate_name, candidate_config_json, quality_delta, render_time_delta_pct,
                   vram_delta_mb, complexity, risk, pareto_optimal, status, notes, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                tuple(rec.values()),
            )
        log_event(
            "experiment_recorded",
            f"Experiment {c['name']} ({status}, pareto={c['pareto_optimal']}) for: {problem}",
            project_id=project_id,
            payload={"experiment_id": eid, "quality_delta": c["quality_delta"]},
            db_path=db_path,
        )
        out.append(rec)
    return out
