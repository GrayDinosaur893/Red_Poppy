"""Deterministic Self-Diagnostic & Root-Cause Hypothesis Engine (never fabricates proof)."""
import json
from pathlib import Path

from intelligence.memory.db import DB_PATH, get_conn, init_db, log_event, new_id, now_iso

RULES = {
    "geometry.silhouette_iou": [
        (
            "Procedural box proportions differ from vanilla Java EntityModel dimensions.",
            0.78,
            ["validation/mc_box_uv.py", "validation/entity_specs/"],
            "Compare model bounding box px measurements against vanilla EntityModel spec.",
        ),
        (
            "Joint pivot offset (shoulder/hip/head) shifts limb silhouette.",
            0.55,
            ["validation/mc_box_uv.py", "animation/adapter.py"],
            "Render neutral pose orthographic views and verify pivot_px coordinates.",
        ),
    ],
    "geometry.bbox_match": [
        (
            "Character height/width ratio or scale factor deviates from reference.",
            0.74,
            ["validation/entity_specs/", "assets/characters.json"],
            "Measure pixel width/height ratio against approved reference bounding box.",
        ),
    ],
    "texture.color_sim": [
        (
            "Procedural or mis-mapped UV texture instead of exact vanilla box-UV atlas coordinates.",
            0.84,
            ["validation/mc_box_uv.py", "world/vanilla_mats.py"],
            "Verify atlas_size, UV offsets, and Closest texture interpolation.",
        ),
    ],
    "appearance.ssim": [
        (
            "Combined geometry + texture + shading divergence from reference.",
            0.72,
            ["validation/mc_box_uv.py", "engine/shaders.py"],
            "Inspect diff heatmap to isolate silhouette edge error vs interior UV error.",
        ),
    ],
    "geometry.edge_sim": [
        (
            "Silhouette edges or internal limb creases do not align with reference.",
            0.68,
            ["validation/mc_box_uv.py", "camera_system/rig.py"],
            "Check camera focal length and part offsets against reference view.",
        ),
    ],
}


def diagnose_defect(defect: dict, db_path: Path = DB_PATH) -> list[dict]:
    init_db(db_path)
    cat = defect["category"]
    entries = RULES.get(cat, [(
        f"Unclassified deviation in {cat}; manual inspection required.",
        0.35,
        ["intelligence/evaluation/evaluator.py"],
        "Open comparison strip and heatmap to classify visually.",
    )])
    out = []
    ts = now_iso()
    for hyp, conf, files, rec_test in entries:
        diag_id = new_id("diag")
        supporting = [f"Measured {defect['measured_value']*100:.2f}% < threshold {defect['threshold']*100:.2f}% (gap {defect['diff_value']*100:.2f}%)"]
        contradicting = []
        rec = {
            "diagnosis_id": diag_id,
            "defect_id": defect["defect_id"],
            "hypothesis": hyp,
            "supporting_evidence_json": json.dumps(supporting),
            "contradicting_evidence_json": json.dumps(contradicting),
            "confidence": conf,
            "files_involved_json": json.dumps(files),
            "recommended_test": rec_test,
            "is_proven": 0,  # Strictly unverified until confirmed by isolated experiment!
            "created_at": ts,
        }
        with get_conn(db_path) as conn:
            conn.execute(
                """INSERT INTO diagnoses (diagnosis_id, defect_id, hypothesis, supporting_evidence_json,
                   contradicting_evidence_json, confidence, files_involved_json, recommended_test, is_proven, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                tuple(rec.values()),
            )
        out.append(rec)
    log_event(
        "diagnosis_generated",
        f"Generated {len(out)} hypothesis(es) for {defect['defect_id']} ({cat})",
        project_id=defect["project_id"], scene_id=defect["scene_id"], render_id=defect.get("render_id"),
        db_path=db_path,
    )
    return out
