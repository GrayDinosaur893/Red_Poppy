"""Project Lifecycle Manager (Mode A active logging + Mode B retrospective + reopen)."""
import json
from pathlib import Path

from intelligence.memory.db import DATA_DIR, DB_PATH, get_conn, init_db, log_event, new_id, now_iso


def create_project(name: str, description: str = "", project_id: str | None = None, db_path: Path = DB_PATH) -> dict:
    init_db(db_path)
    pid = project_id or new_id("proj")
    ts = now_iso()
    with get_conn(db_path) as conn:
        conn.execute(
            """INSERT INTO projects (project_id, name, status, version, description, created_at, updated_at)
               VALUES (?, ?, 'ACTIVE', 1, ?, ?, ?)""",
            (pid, name, description, ts, ts),
        )
    log_event("project_created", f"Project '{name}' started (ACTIVE v1)", project_id=pid, db_path=db_path)
    return {"project_id": pid, "name": name, "status": "ACTIVE", "version": 1, "created_at": ts}


def reopen_project(project_id: str, reason: str, db_path: Path = DB_PATH) -> dict:
    """Reopen a COMPLETED project with incremented version while preserving ALL previous history."""
    init_db(db_path)
    ts = now_iso()
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT version, name FROM projects WHERE project_id=?", (project_id,)).fetchone()
        if not row:
            raise ValueError(f"Unknown project: {project_id}")
        nv = int(row["version"]) + 1
        conn.execute(
            "UPDATE projects SET status='ACTIVE', version=?, updated_at=? WHERE project_id=?",
            (nv, ts, project_id),
        )
    log_event("project_reopened", f"Reopened project '{row['name']}' as v{nv}: {reason}", project_id=project_id, db_path=db_path)
    return {"project_id": project_id, "status": "ACTIVE", "version": nv}


def complete_project(project_id: str, db_path: Path = DB_PATH) -> dict:
    """Explicit human completion trigger -> freeze snapshot -> retrospective -> global knowledge update."""
    init_db(db_path)
    ts = now_iso()
    with get_conn(db_path) as conn:
        proj = conn.execute("SELECT * FROM projects WHERE project_id=?", (project_id,)).fetchone()
        if not proj:
            raise ValueError(f"Unknown project: {project_id}")
        conn.execute("UPDATE projects SET status='ANALYZING', updated_at=? WHERE project_id=?", (ts, project_id))

        renders = [dict(r) for r in conn.execute("SELECT * FROM renders WHERE project_id=?", (project_id,)).fetchall()]
        defects = [dict(d) for d in conn.execute("SELECT * FROM defects WHERE project_id=?", (project_id,)).fetchall()]
        exps = [dict(e) for e in conn.execute("SELECT * FROM experiments WHERE project_id=?", (project_id,)).fetchall()]
        events = [dict(ev) for ev in conn.execute("SELECT * FROM events WHERE project_id=? ORDER BY event_id", (project_id,)).fetchall()]

    resolved = [d for d in defects if d["status"] == "resolved"]
    unresolved = [d for d in defects if d["status"] != "resolved"]

    sev_counts = {}
    for d in defects:
        sev_counts[d["severity"]] = sev_counts.get(d["severity"], 0) + 1

    # Promote confirmed/resolved defect patterns into Global Reusable Knowledge
    promoted = []
    for d in resolved:
        key = f"{d['category']}::{d['asset_id'] or 'global'}"
        with get_conn(db_path) as conn:
            existing = conn.execute("SELECT * FROM global_knowledge WHERE pattern_key=?", (key,)).fetchone()
            if existing:
                projs = json.loads(existing["evidence_projects_json"] or "[]")
                if project_id not in projs:
                    projs.append(project_id)
                sc = int(existing["success_count"]) + 1
                conf_st = "Confirmed" if sc >= 2 else "Tested"
                conn.execute(
                    "UPDATE global_knowledge SET evidence_projects_json=?, success_count=?, confidence_status=?, updated_at=? WHERE knowledge_id=?",
                    (json.dumps(projs), sc, conf_st, ts, existing["knowledge_id"]),
                )
                promoted.append(key)
            else:
                kid = new_id("know")
                hist = json.loads(d["resolution_history_json"] or "[]")
                sol = hist[-1]["note"] if hist else "See project experiment log."
                conn.execute(
                    """INSERT INTO global_knowledge (knowledge_id, pattern_key, category, problem_summary,
                       recommended_solution, failed_approaches_json, conditions_json, evidence_projects_json,
                       confidence_status, success_count, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'Tested', 1, ?)""",
                    (
                        kid, key, d["category"], d["description"], sol,
                        json.dumps([]), json.dumps({"asset_id": d["asset_id"]}),
                        json.dumps([project_id]), ts,
                    ),
                )
                promoted.append(key)

    snapshot = {
        "project_id": project_id,
        "name": proj["name"],
        "version": proj["version"],
        "completed_at": ts,
        "render_count": len(renders),
        "defect_count": len(defects),
        "resolved_defects": len(resolved),
        "unresolved_defects": len(unresolved),
        "severity_distribution": sev_counts,
        "experiment_count": len(exps),
        "event_count": len(events),
        "promoted_knowledge_keys": promoted,
        "limits": [
            "Retrospective covers recorded database events only.",
            "Static frame metrics cannot verify audio sync or single-frame motion glitches.",
        ],
    }

    rep_dir = DATA_DIR / "reports" / project_id
    rep_dir.mkdir(parents=True, exist_ok=True)
    json_out = rep_dir / f"retrospective_v{proj['version']}.json"
    md_out = rep_dir / f"retrospective_v{proj['version']}.md"
    json_out.write_text(json.dumps(snapshot, indent=2), encoding="utf8")
    md_lines = [
        f"# Project Retrospective — {proj['name']} (`v{proj['version']}`)",
        "",
        f"- **Project ID:** `{project_id}`",
        f"- **Completed At:** `{ts}`",
        f"- **Renders Evaluated:** `{len(renders)}`",
        f"- **Defects:** `{len(defects)}` total (`{len(resolved)}` resolved, `{len(unresolved)}` unresolved)",
        f"- **Experiments Recorded:** `{len(exps)}`",
        f"- **Immutable Events Archived:** `{len(events)}`",
        f"- **Global Knowledge Updated:** `{', '.join(promoted) if promoted else 'None'}`",
        "",
        "## Severity Distribution",
        json.dumps(sev_counts, indent=2),
        "",
        "## Limitations",
        "- Measured facts are separated from unverified diagnostic hypotheses.",
        "- Source-derived references do not replace independent in-game screenshots (`PENDING_PHASE2`).",
    ]
    md_out.write_text("\n".join(md_lines) + "\n", encoding="utf8")

    with get_conn(db_path) as conn:
        conn.execute(
            "UPDATE projects SET status='COMPLETED', completed_at=?, frozen_snapshot_json=?, updated_at=? WHERE project_id=?",
            (ts, json.dumps(snapshot), ts, project_id),
        )
    log_event(
        "project_completed",
        f"Project '{proj['name']}' COMPLETED (v{proj['version']}); retrospective written to {md_out.name}",
        project_id=project_id,
        payload={"retrospective_md": str(md_out), "promoted": promoted},
        db_path=db_path,
    )
    return {"snapshot": snapshot, "md_path": str(md_out), "json_path": str(json_out)}
