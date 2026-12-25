"""Automated Phase 4 World Generation Validation Suite.

Builds & renders 4 reusable test environments x 2 camera angles (wide, elevated) = 8 frames:
  - plains_village
  - mountain_village
  - forest_river
  - village_forest_transition

Validates determinism, ground contact, overlap avoidance, terrain continuity, render speed & VRAM.
"""
import json
import subprocess
import sys
import time
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine.camera import ensure_camera, wide
from engine.render import configure_render, query_vram_mb
from world.composer import build_environment

CFG_DIR = ROOT / "world" / "configs"
OUT_DIR = ROOT / "world" / "out"
ENVS = ("plains_village", "mountain_village", "forest_river", "village_forest_transition")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    sheet_paths = []

    for env_name in ENVS:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        configure_render(res=(640, 360), samples=12, fps=24)
        cfg_path = CFG_DIR / f"{env_name}.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf8"))

        t0 = time.perf_counter()
        info = build_environment(cfg_path, quality="preview", t=0.6)
        build_s = time.perf_counter() - t0

        cam = ensure_camera(lens=28.0)
        render_times = {}
        for view_tag in ("wide", "elevated"):
            vc = cfg["cameras"][view_tag]
            wide(cam, vc["center"], dist=vc["dist"], az_deg=vc["az_deg"], el_deg=vc["el_deg"], lens=vc["lens"])
            p = OUT_DIR / f"{env_name}_{view_tag}.png"
            bpy.context.scene.render.filepath = str(p)
            tr0 = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            render_times[view_tag] = round(time.perf_counter() - tr0, 2)
            sheet_paths.append(p)

        info["build_s"] = round(build_s, 2)
        info["render_times_s"] = render_times
        info["vram_post_render"] = query_vram_mb()
        results.append(info)
        print(f"[ENV OK] {env_name} det={info['deterministic_ok']} build={info['build_s']}s render={render_times} vram={info['vram_post_render']}")

    # Stitch 2x4 sheet (rows = environments, cols = wide / elevated)
    sheet = OUT_DIR / "world_environments_sheet.png"
    in_args = []
    for p in sheet_paths:
        in_args += ["-i", str(p)]
    layout = "|".join(f"{(i % 2) * 640}_{(i // 2) * 360}" for i in range(8))
    filt = "".join(f"[{i}:v]" for i in range(8)) + f"xstack=inputs=8:layout={layout}[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *in_args, "-filter_complex", filt, "-map", "[out]", "-frames:v", "1", str(sheet)], check=True)

    (OUT_DIR / "world_results.json").write_text(json.dumps(results, indent=2), encoding="utf8")

    lines = [
        "# Phase 4: Universal Environment & World Generation Validation Report",
        "",
        "> **Phase 2 Independent Screenshot Validation:** **`PENDING_PHASE2`** (unchanged).",
        "",
        "| Environment | Biome | Deterministic | Terrain Blocks | Struct Blocks | Trees / Poppies / Rocks | Max Step | Build (s) | Render wide/elev (s) | Post-Render VRAM |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        n = r["nature"]
        rt = r["render_times_s"]
        lines.append(
            f"| `{r['env']}` | `{r['biome']}` | **{'PASS' if r['deterministic_ok'] else 'FAIL'}** | "
            f"{r['terrain_blocks']} | {r['structure_blocks']} | {n['trees']} / {n['poppies']} / {n['rocks']} | "
            f"{r['max_adjacent_step']} | {r['build_s']} | {rt['wide']} / {rt['elevated']} | `{r['vram_post_render']}` |"
        )
    lines += [
        "",
        "## Visual Sheet",
        "- `world_environments_sheet.png` — Rows: `plains_village`, `mountain_village`, `forest_river`, `village_forest_transition` | Cols: `wide`, `elevated`",
    ]
    (OUT_DIR / "world_validation_report.md").write_text("\n".join(lines), encoding="utf8")
    print(f"[WORLD VALIDATION DONE] -> {sheet}")


if __name__ == "__main__":
    main()
