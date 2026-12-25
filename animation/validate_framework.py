"""Automated Validation Suite for Red Poppy Phase 3 Universal Animation Framework.

Tests:
  - All 16 motion primitives across 4 distinct rig types:
      iron_golem (biped heavy), baby_villager (villager child), zombie (biped undead), fox (quadruped)
  - Reports unsupported motions honestly (never forces invalid joints)
  - Verifies AnimationStateMachine cross-fade blending deterministically
  - Verifies ground-contact snapping keeps lowest contact vertex flush at Z=0
  - Renders 4x3 multi-rig contact sheet -> animation/out/universal_framework_sheet.png
  - Keeps Phase 2 independent screenshot validation marked PENDING_PHASE2.
"""
import json
import math
import subprocess
import sys
import time
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from animation.adapter import UniversalRigAdapter, load_profile
from animation.core import AnimationStateMachine
from animation.motions import MOTION_SPECS, check_compatibility, sample_motion
from engine.camera import ensure_camera, look_at
from engine.render import configure_render
from validation.mc_box_uv import build_from_spec

OUT_DIR = ROOT / "animation" / "out"
CAST_ORDER = ("iron_golem", "baby_villager", "zombie", "fox")
SHOWCASE = {
    "iron_golem":    [("idle", 0.35), ("walk", 0.25), ("offer", 0.5)],
    "baby_villager": [("idle", 0.35), ("walk", 0.20), ("head_tilt", 0.5)],
    "zombie":        [("idle", 0.35), ("walk", 0.22), ("run", 0.14)],
    "fox":           [("idle", 0.35), ("walk", 0.18), ("sit", 0.45)],
}
CAM_FRAMING = {
    "iron_golem":    (3.35, 1.38),
    "baby_villager": (1.85, 0.72),
    "zombie":        (2.55, 0.98),
    "fox":           (1.75, 0.48),
}


def _setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_render(res=(384, 384), samples=12, fps=24)
    scene = bpy.context.scene
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    world = scene.world or bpy.data.worlds.new("AnimValWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.76, 0.84, 0.94, 1.0)
        bg.inputs["Strength"].default_value = 0.78
    sun = bpy.data.lights.new("AnimSun", type="SUN")
    sun.energy = 2.2
    so = bpy.data.objects.new("AnimSun", sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = (math.radians(48), math.radians(15), math.radians(-30))
    cam = ensure_camera(lens=45.0)
    cam.data.type = "ORTHO"
    return cam


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    matrix = {}
    ground_errors = {}
    sheet_paths = []
    t0 = time.perf_counter()

    for cid in CAST_ORDER:
        cam = _setup_scene()
        profile = load_profile(cid)
        spec_path = ROOT / profile["spec"]
        tex_path = ROOT / profile["texture"]
        rig = build_from_spec(spec_path, tex_path, name=f"fw_{cid}", loc=(0, 0, 0))
        adapter = UniversalRigAdapter(rig, profile)

        # Compatibility matrix over ALL 16 motion primitives
        matrix[cid] = {}
        for mname in MOTION_SPECS:
            ok, reason = check_compatibility(mname, adapter)
            matrix[cid][mname] = {"supported": ok, "reason": reason}
            if ok:
                pose = sample_motion(mname, 0.25, adapter.params, profile["rig_type"])
                adapter.apply_pose(pose, base_yaw_deg=0.0, ground_snap=(mname != "jump"))

        # Showcase renders (3 compatible motions per rig, 3/4 view)
        ortho_scale, target_z = CAM_FRAMING[cid]
        cam.data.ortho_scale = ortho_scale
        ground_errors[cid] = {}
        for mname, mt in SHOWCASE[cid]:
            pose = sample_motion(mname, mt, adapter.params, profile["rig_type"])
            adapter.apply_pose(pose, base_yaw_deg=36.0, ground_snap=True)
            ground_errors[cid][mname] = round(adapter.world_min_z(), 4)
            look_at(cam, (0.0, -7.0, target_z), (0.0, 0.0, target_z))
            p = OUT_DIR / f"{cid}_{mname}.png"
            bpy.context.scene.render.filepath = str(p)
            bpy.ops.render.render(write_still=True)
            sheet_paths.append(p)

    elapsed = time.perf_counter() - t0

    # Test deterministic AnimationStateMachine blending (idle -> walk -> offer)
    sm = AnimationStateMachine({
        "idle": lambda tt, pr: sample_motion("idle", tt, pr, "biped"),
        "walk": lambda tt, pr: sample_motion("walk", tt, pr, "biped"),
        "offer": lambda tt, pr: sample_motion("offer", tt, pr, "biped"),
    })
    sched = [(0.0, "idle", 0.0), (1.0, "walk", 0.35), (2.5, "offer", 0.40)]
    g_params = load_profile("iron_golem")["motion_params"]
    blend_mid = sm.evaluate(2.70, sched, g_params)
    blend_end = sm.evaluate(3.20, sched, g_params)
    sm_ok = (blend_mid["joints"]["right_shoulder"][0] < 0.0) and (abs(blend_end["joints"]["right_shoulder"][0] + 72.0) < 1e-3)

    # Stitch 4x3 contact sheet
    sheet = OUT_DIR / "universal_framework_sheet.png"
    in_args = []
    for p in sheet_paths:
        in_args += ["-i", str(p)]
    layout = "|".join(f"{(i % 3) * 384}_{(i // 3) * 384}" for i in range(12))
    filt = "".join(f"[{i}:v]" for i in range(12)) + f"xstack=inputs=12:layout={layout}[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *in_args, "-filter_complex", filt, "-map", "[out]", "-frames:v", "1", str(sheet)], check=True)

    results = {
        "phase2_independent_status": "PENDING_PHASE2",
        "elapsed_s": round(elapsed, 2),
        "state_machine_blend_ok": sm_ok,
        "blend_mid_r_shoulder_x": round(blend_mid["joints"]["right_shoulder"][0], 2),
        "blend_end_r_shoulder_x": round(blend_end["joints"]["right_shoulder"][0], 2),
        "ground_min_z_blocks": ground_errors,
        "compatibility_matrix": matrix,
    }
    (OUT_DIR / "framework_results.json").write_text(json.dumps(results, indent=2), encoding="utf8")

    # Markdown report
    lines = [
        "# Phase 3: Universal Character Animation Framework Validation Report",
        "",
        "> **Phase 2 Independent Screenshot Validation:** **`PENDING_PHASE2`** (unchanged).",
        "",
        f"- **Render time (12 showcase frames: 4 rigs × 3 motions):** `{elapsed:.2f}s`",
        f"- **State machine blend test (`idle → walk → offer`):** **`{'PASS' if sm_ok else 'FAIL'}`** "
        f"(mid={results['blend_mid_r_shoulder_x']}°, settled={results['blend_end_r_shoulder_x']}°)",
        f"- **Contact sheet:** `universal_framework_sheet.png` (Rows: `iron_golem`, `baby_villager`, `zombie`, `fox`)",
        "",
        "## Compatibility Matrix (16 Motions × 4 Rigs)",
        "",
        "| Motion | `iron_golem` | `baby_villager` | `zombie` | `fox` (quadruped) |",
        "|---|---|---|---|---|",
    ]
    for mname in MOTION_SPECS:
        row = [f"`{mname}`"]
        for cid in CAST_ORDER:
            cell = matrix[cid][mname]
            row.append("PASS" if cell["supported"] else "UNSUPPORTED")
        lines.append("| " + " | ".join(row) + " |")

    lines += ["", "## Ground-Contact Snapping Check (World Min Z in blocks, target `0.0`)", ""]
    for cid in CAST_ORDER:
        items = ", ".join(f"`{k}`: `{v}`" for k, v in ground_errors[cid].items())
        lines.append(f"- **`{cid}`:** {items}")

    lines += [
        "",
        "## Unsupported Motions Log",
        "",
    ]
    for cid in CAST_ORDER:
        unsup = [m for m, c in matrix[cid].items() if not c["supported"]]
        if unsup:
            lines.append(f"- **`{cid}`:** {', '.join(f'`{u}`' for u in unsup)}")
    (OUT_DIR / "framework_validation_report.md").write_text("\n".join(lines), encoding="utf8")
    print(f"[FRAMEWORK VALIDATION DONE] sm_ok={sm_ok} elapsed={elapsed:.2f}s -> {sheet}")


if __name__ == "__main__":
    main()
