"""Human-Readable Markdown & Machine-Readable JSON Report Generator."""
import json
from pathlib import Path

from intelligence.memory.db import DATA_DIR, DB_PATH, get_conn


def write_render_report(eval_result: dict, defects: list[dict], diagnoses: list[dict], experiments: list[dict], perf: dict | None = None, db_path: Path = DB_PATH) -> dict:
    pid = eval_result["project_id"]
    rid = eval_result["render_id"]
    rep_dir = DATA_DIR / "reports" / pid
    rep_dir.mkdir(parents=True, exist_ok=True)
    md_path = rep_dir / f"{rid}_report.md"
    json_path = rep_dir / f"{rid}_record.json"

    bundle = {
        "schema_version": "1.0.0",
        "evaluation": eval_result,
        "defects": defects,
        "diagnoses": diagnoses,
        "experiments": experiments,
        "performance": perf or {},
    }
    json_path.write_text(json.dumps(bundle, indent=2), encoding="utf8")

    m = eval_result.get("metrics", {})
    lines = [
        f"# Render Evaluation Report — `{eval_result['asset_id']}` (`{rid}`)",
        "",
        f"- **Project:** `{pid}` | **Scene:** `{eval_result['scene_id']}` | **Reference:** `{eval_result['ref_id']}`",
        f"- **Status:** `{eval_result['status']}` | **Compatibility:** `{eval_result['compatibility']['status']}`",
        "",
    ]
    if "geometry" in m:
        lines += [
            "## Metrics Breakdown",
            f"- **Silhouette IoU:** `{m['geometry']['silhouette_iou']*100:.2f}%`",
            f"- **Bounding Box Match:** `{m['geometry']['bbox_match']*100:.2f}%`",
            f"- **Edge Similarity:** `{m['geometry']['edge_sim']*100:.2f}%`",
            f"- **Color/Texture Similarity:** `{m['texture']['color_sim']*100:.2f}%` (sharpness ratio `{m['texture']['sharpness_ratio']}`)",
            f"- **SSIM:** `{m['appearance']['ssim']*100:.2f}%`",
            f"- **Luminance Delta:** `{m['appearance']['luma_delta']}`",
            "",
        ]
    if eval_result.get("comparison_image_path"):
        lines += [f"**Evidence Strip:** `{eval_result['comparison_image_path']}`", ""]

    lines += [f"## Detected Defects ({len(defects)})"]
    for d in defects:
        lines.append(f"- **[{d['severity']}]** `{d['category']}` — {d['description']} (status: `{d['status']}`)")
    if not defects:
        lines.append("- None detected within configured thresholds.")

    if diagnoses:
        lines += ["", "## Diagnostic Hypotheses (Unproven Until Experimentally Verified)"]
        for dg in diagnoses:
            lines.append(f"- (conf `{dg['confidence']:.2f}`, proven=`{bool(dg['is_proven'])}`) {dg['hypothesis']} — *Test:* {dg['recommended_test']}")

    if experiments:
        lines += ["", "## Candidate Solutions & Pareto Trade-Offs"]
        for ex in experiments:
            lines.append(f"- **`{ex['candidate_name']}`** (pareto=`{bool(ex['pareto_optimal'])}`): quality Δ `{ex['quality_delta']:+.2f}`, time Δ `{ex['render_time_delta_pct']:+.1f}%`, VRAM Δ `{ex['vram_delta_mb']:+.0f} MiB`")

    if perf:
        lines += [
            "",
            "## Performance Telemetry",
            f"- Duration: `{perf.get('duration_s')}s` | Samples: `{perf.get('sample_count')}`",
            f"- Peak RAM: `{perf.get('peak_ram_mb')} MiB` | Avg CPU: `{perf.get('avg_cpu_pct')}%`",
            f"- Peak VRAM: `{perf.get('peak_vram_mb')} / {perf.get('vram_total_mb')} MiB` | Avg GPU: `{perf.get('avg_gpu_util_pct')}%` | Temp: `{perf.get('peak_gpu_temp_c')}°C`",
        ]

    md_path.write_text("\n".join(lines) + "\n", encoding="utf8")
    return {"md_path": str(md_path), "json_path": str(json_path)}
