"""Reference Intelligence Registry — metadata, versioning, approval, and compatibility checks."""
import json
from pathlib import Path
from PIL import Image

from intelligence.memory.db import DB_PATH, get_conn, init_db, log_event, new_id, now_iso


def register_reference(
    asset_id: str,
    view_angle: str,
    file_path: Path,
    category: str = "entity",
    lighting: str = "neutral_studio",
    pose: str = "neutral",
    source: str = "vanilla_26.1.1",
    approval_status: str = "approved",
    version: str = "1.0.0",
    tolerance: dict | None = None,
    eval_dimensions: list[str] | None = None,
    db_path: Path = DB_PATH,
) -> dict:
    init_db(db_path)
    fp = Path(file_path)
    res_str = None
    if fp.exists():
        with Image.open(fp) as im:
            res_str = f"{im.width}x{im.height}"
    ref_id = f"ref_{asset_id}_{view_angle}_{version.replace('.', '_')}"
    dims = eval_dimensions or ["geometry", "texture", "lighting", "camera"]
    rec = {
        "ref_id": ref_id,
        "asset_id": asset_id,
        "category": category,
        "view_angle": view_angle,
        "file_path": str(fp),
        "resolution": res_str,
        "lighting": lighting,
        "pose": pose,
        "source": source,
        "approval_status": approval_status,
        "version": version,
        "tolerance_json": json.dumps(tolerance or {}),
        "eval_dimensions_json": json.dumps(dims),
        "created_at": now_iso(),
    }
    with get_conn(db_path) as conn:
        conn.execute(
            """INSERT OR REPLACE INTO reference_registry
               (ref_id, asset_id, category, view_angle, file_path, resolution, lighting, pose,
                source, approval_status, version, tolerance_json, eval_dimensions_json, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            tuple(rec.values()),
        )
    log_event("reference_registered", f"Registered {ref_id} ({approval_status})", payload={"ref_id": ref_id, "source": source}, db_path=db_path)
    return rec


def get_reference(ref_id: str, db_path: Path = DB_PATH) -> dict | None:
    init_db(db_path)
    with get_conn(db_path) as conn:
        row = conn.execute("SELECT * FROM reference_registry WHERE ref_id=?", (ref_id,)).fetchone()
    return dict(row) if row else None


def check_compatibility(ref: dict, cand_path: Path, cand_angle: str, cand_pose: str = "neutral", cand_lighting: str = "neutral_studio") -> dict:
    """Validate that render and reference are truly comparable before trusting metrics."""
    issues = []
    if ref["approval_status"] != "approved":
        issues.append(f"Reference approval_status is '{ref['approval_status']}' (not approved)")
    if ref["view_angle"] != cand_angle:
        issues.append(f"View angle mismatch: ref='{ref['view_angle']}' vs cand='{cand_angle}'")
    if ref["pose"] != cand_pose:
        issues.append(f"Pose mismatch: ref='{ref['pose']}' vs cand='{cand_pose}'")
    if ref["lighting"] != cand_lighting:
        issues.append(f"Lighting mismatch: ref='{ref['lighting']}' vs cand='{cand_lighting}'")
    if cand_path.exists() and ref.get("resolution"):
        with Image.open(cand_path) as im:
            cres = f"{im.width}x{im.height}"
        if cres != ref["resolution"]:
            issues.append(f"Resolution mismatch: ref='{ref['resolution']}' vs cand='{cres}'")

    status = "COMPATIBLE" if not issues else "INCOMPATIBLE"
    return {"status": status, "issues": issues}
