"""Multi-Dimension Visual Reference Comparison Engine (reuses validation/metrics.py)."""
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw

from intelligence.memory.db import DATA_DIR, DB_PATH, get_conn, init_db, log_event, new_id, now_iso
from intelligence.reference_registry.registry import check_compatibility, get_reference
from validation.metrics import (
    _fg_mask,
    _load_rgba,
    bbox_metrics,
    color_similarity,
    compare_and_save_diff,
    silhouette_iou,
    ssim_score,
)


def _edge_similarity(a: np.ndarray, b: np.ndarray) -> float:
    ga = np.clip(a[..., :3].mean(axis=2) * 255, 0, 255).astype(np.uint8)
    gb = np.clip(b[..., :3].mean(axis=2) * 255, 0, 255).astype(np.uint8)
    ea = cv2.Canny(ga, 60, 140) > 0
    eb = cv2.Canny(gb, 60, 140) > 0
    union = np.logical_or(ea, eb).sum()
    if union == 0:
        return 1.0
    return float(np.logical_and(ea, eb).sum() / union)


def _sharpness(arr: np.ndarray) -> float:
    g = np.clip(arr[..., :3].mean(axis=2) * 255, 0, 255).astype(np.uint8)
    return float(cv2.Laplacian(g, cv2.CV_64F).var())


def _lighting_stats(arr: np.ndarray) -> dict:
    mask = _fg_mask(arr)
    vals = arr[..., :3].mean(axis=2)[mask] if mask.any() else arr[..., :3].mean(axis=2).ravel()
    return {
        "mean_luma": round(float(vals.mean()), 4),
        "contrast_std": round(float(vals.std()), 4),
        "highlight_clip_pct": round(float((vals > 0.96).mean()), 4),
        "shadow_clip_pct": round(float((vals < 0.04).mean()), 4),
    }


def _framing_stats(arr: np.ndarray) -> dict:
    h, w = arr.shape[:2]
    ys, xs = np.nonzero(_fg_mask(arr))
    if len(xs) == 0:
        return {"subject_present": False, "headroom_pct": 0.0, "center_offset_x": 0.0}
    return {
        "subject_present": True,
        "headroom_pct": round(float(ys.min() / max(1, h)), 4),
        "center_offset_x": round(float((xs.mean() - w * 0.5) / max(1, w)), 4),
    }


def evaluate_render(
    project_id: str,
    scene_id: str,
    asset_id: str,
    ref_id: str,
    cand_path: Path,
    cand_angle: str,
    cand_pose: str = "neutral",
    cand_lighting: str = "neutral_studio",
    config_version: str = "1.0.0",
    config: dict | None = None,
    perf: dict | None = None,
    db_path: Path = DB_PATH,
) -> dict:
    init_db(db_path)
    ref = get_reference(ref_id, db_path=db_path)
    if ref is None:
        raise ValueError(f"Unknown reference: {ref_id}")

    cand_p = Path(cand_path)
    ref_p = Path(ref["file_path"])
    render_id = new_id("rnd")
    ev_dir = DATA_DIR / "evidence" / project_id / render_id
    ev_dir.mkdir(parents=True, exist_ok=True)
    comp_out = ev_dir / f"{asset_id}_{cand_angle}_comparison.png"
    heat_out = ev_dir / f"{asset_id}_{cand_angle}_heatmap.png"

    compat = check_compatibility(ref, cand_p, cand_angle, cand_pose=cand_pose, cand_lighting=cand_lighting)
    if compat["status"] != "COMPATIBLE":
        status = "INVALID"
        metrics = {"compatibility_issues": compat["issues"]}
        comp_path_s = None
        heat_path_s = None
    else:
        base_m = compare_and_save_diff(ref_p, cand_p, comp_out, title=f"{asset_id} {cand_angle} ({render_id[-6:]})")
        a, b = _load_rgba(ref_p), _load_rgba(cand_p)
        edge_sim = _edge_similarity(a, b)
        sh_ref, sh_cand = _sharpness(a), _sharpness(b)
        sh_ratio = round(sh_cand / max(1e-6, sh_ref), 4)
        la, lb = _lighting_stats(a), _lighting_stats(b)
        fb = _framing_stats(b)

        # Standalone enlarged diff heatmap for dashboard overlay
        err = np.abs(a[..., :3] * a[..., 3:4] - b[..., :3] * b[..., 3:4]).mean(axis=2)
        aerr = np.abs(a[..., 3] - b[..., 3]) * 0.8
        mag = np.clip((err + aerr) * 3.0, 0.0, 1.0)
        heat = np.zeros((*mag.shape, 3), dtype=np.uint8)
        heat[..., 0] = (mag * 255).astype(np.uint8)
        heat[..., 1] = (np.clip(mag * 1.4 - 0.5, 0.0, 1.0) * 180).astype(np.uint8)
        heat[..., 2] = (np.clip(1.0 - mag, 0.0, 1.0) * 40).astype(np.uint8)
        Image.fromarray(heat).save(heat_out)

        metrics = {
            "geometry": {
                "silhouette_iou": base_m["silhouette_iou"],
                "bbox_match": base_m["bbox_match"],
                "edge_sim": round(edge_sim, 5),
                "dw_px": base_m["dw_px"],
                "dh_px": base_m["dh_px"],
            },
            "texture": {
                "color_sim": base_m["color_sim"],
                "sharpness_ref": round(sh_ref, 2),
                "sharpness_cand": round(sh_cand, 2),
                "sharpness_ratio": sh_ratio,
            },
            "appearance": {
                "ssim": base_m["ssim"],
                "ref_lighting": la,
                "cand_lighting": lb,
                "luma_delta": round(lb["mean_luma"] - la["mean_luma"], 4),
            },
            "camera": fb,
            "limitations": [
                "Source-derived reference comparison cannot replace independent in-game screenshots.",
                "Static frame metrics cannot detect single-frame motion glitches or verify audio.",
            ],
        }
        status = "EVALUATED"
        comp_path_s = str(comp_out)
        heat_path_s = str(heat_out)

    ts = now_iso()
    with get_conn(db_path) as conn:
        conn.execute(
            """INSERT INTO renders (render_id, project_id, scene_id, asset_id, ref_id, file_path,
               config_version, config_json, metrics_json, perf_json, status, compatibility_status,
               comparison_image_path, heatmap_path, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                render_id, project_id, scene_id, asset_id, ref_id, str(cand_p),
                config_version, json.dumps(config or {}), json.dumps(metrics), json.dumps(perf or {}),
                status, compat["status"], comp_path_s, heat_path_s, ts,
            ),
        )
    log_event(
        "render_evaluated",
        f"Evaluated {render_id} ({asset_id}/{cand_angle}): {status} [{compat['status']}]",
        project_id=project_id, scene_id=scene_id, render_id=render_id, config_version=config_version,
        payload={"compatibility": compat, "status": status},
        db_path=db_path,
    )
    return {
        "render_id": render_id,
        "project_id": project_id,
        "scene_id": scene_id,
        "asset_id": asset_id,
        "ref_id": ref_id,
        "status": status,
        "compatibility": compat,
        "metrics": metrics,
        "comparison_image_path": comp_path_s,
        "heatmap_path": heat_path_s,
        "created_at": ts,
    }
