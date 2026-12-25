"""Defect Detection & Configurable Threshold Manager."""
import json
from pathlib import Path

from intelligence.memory.db import DB_PATH, get_conn, init_db, log_event, new_id, now_iso

THRESHOLDS_PATH = Path(__file__).resolve().parent.parent / "config" / "thresholds.json"


def load_thresholds(asset_id: str | None = None) -> dict:
    cfg = json.loads(THRESHOLDS_PATH.read_text(encoding="utf8"))
    thr = dict(cfg["default"])
    if asset_id and asset_id in cfg.get("assets", {}):
        thr.update(cfg["assets"][asset_id])
    return thr


def _severity(gap: float) -> str:
    if gap >= 0.20:
        return "Critical"
    if gap >= 0.10:
        return "High"
    if gap >= 0.04:
        return "Medium"
    return "Low"


def detect_defects(eval_result: dict, config_version: str = "1.0.0", db_path: Path = DB_PATH) -> list[dict]:
    init_db(db_path)
    if eval_result["status"] != "EVALUATED":
        return []

    asset_id = eval_result["asset_id"]
    thr = load_thresholds(asset_id)
    m = eval_result["metrics"]
    checks = [
        ("geometry", "silhouette_iou", m["geometry"]["silhouette_iou"], thr["silhouette_iou_min"], "Silhouette IoU below threshold"),
        ("geometry", "bbox_match", m["geometry"]["bbox_match"], thr["bbox_match_min"], "Bounding-box proportions mismatch"),
        ("geometry", "edge_sim", m["geometry"]["edge_sim"], thr["edge_sim_min"], "Edge contour mismatch"),
        ("texture", "color_sim", m["texture"]["color_sim"], thr["color_sim_min"], "Color/texture similarity below threshold"),
        ("appearance", "ssim", m["appearance"]["ssim"], thr["ssim_min"], "Structural similarity (SSIM) below threshold"),
    ]

    found = []
    ts = now_iso()
    for cat, metric_key, measured, expected_min, desc in checks:
        if measured < expected_min:
            gap = round(expected_min - measured, 5)
            sev = _severity(gap)
            did = new_id("def")
            rec = {
                "defect_id": did,
                "project_id": eval_result["project_id"],
                "scene_id": eval_result["scene_id"],
                "render_id": eval_result["render_id"],
                "asset_id": asset_id,
                "category": f"{cat}.{metric_key}",
                "description": f"{desc}: measured {measured*100:.2f}% vs min {expected_min*100:.2f}%",
                "severity": sev,
                "measured_value": float(measured),
                "expected_value": float(expected_min),
                "threshold": float(expected_min),
                "diff_value": float(gap),
                "confidence": 0.92,
                "evidence_path": eval_result.get("comparison_image_path"),
                "location": asset_id,
                "possible_causes_json": json.dumps([]),
                "first_detected_version": config_version,
                "status": "confirmed",
                "resolution_history_json": json.dumps([{"ts": ts, "status": "detected", "note": f"Auto-detected from {eval_result['render_id']}"}]),
                "created_at": ts,
                "updated_at": ts,
            }
            with get_conn(db_path) as conn:
                conn.execute(
                    """INSERT INTO defects (defect_id, project_id, scene_id, render_id, asset_id, category,
                       description, severity, measured_value, expected_value, threshold, diff_value, confidence,
                       evidence_path, location, possible_causes_json, first_detected_version, status,
                       resolution_history_json, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    tuple(rec.values()),
                )
            log_event(
                "defect_detected", rec["description"], severity=sev,
                project_id=rec["project_id"], scene_id=rec["scene_id"], render_id=rec["render_id"],
                config_version=config_version, payload={"defect_id": did, "category": rec["category"]},
                db_path=db_path,
            )
            found.append(rec)
    return found


def resolve_defect(defect_id: str, note: str, db_path: Path = DB_PATH) -> None:
    init_db(db_path)
    ts = now_iso()
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT resolution_history_json, project_id, scene_id FROM defects WHERE defect_id=?", (defect_id,)).fetchone()
        if not row:
            raise ValueError(f"Unknown defect: {defect_id}")
        hist = json.loads(row["resolution_history_json"] or "[]")
        hist.append({"ts": ts, "status": "resolved", "note": note})
        conn.execute(
            "UPDATE defects SET status='resolved', resolution_history_json=?, updated_at=? WHERE defect_id=?",
            (json.dumps(hist), ts, defect_id),
        )
    log_event("defect_resolved", f"Resolved {defect_id}: {note}", project_id=row["project_id"], scene_id=row["scene_id"], payload={"defect_id": defect_id}, db_path=db_path)
