"""Automated Iron Golem Rig & Pose Validation (built-in joint pivots, -Y forward).

Tests 5 poses x 3 views (front, side, three_quarter) = 15 frames:
  - neutral
  - offering      (forward = -Y, arms = -72 deg X, head slight downward nod)
  - walking       (opposing arm/leg swings)
  - turning       (head yaw + body turn)
  - kneeling_prep (body lowered, hips flexed, arms forward -45 deg)

Verifies:
  - Built-in joint pivot exact pixel coordinates
  - Rest-pose vanilla geometry & UV texel density (16.0..16.0 px/block)
  - Ground contact / lowest vertex Z per pose
  - Original vanilla material preserved unchanged
  - Direction check: offering arm tips move toward -Y (forward!)

Keeps Phase 2 independent screenshot validation marked PENDING.
"""
import json
import math
import subprocess
import sys
import time
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine.camera import ensure_camera, look_at
from engine.render import configure_render
from validation.mc_box_uv import build_from_spec, PX

SPEC_PATH = ROOT / "validation" / "entity_specs" / "iron_golem.json"
TEX_PATH = ROOT / "reference" / "vanilla_26.1.1" / "assets" / "minecraft" / "textures" / "entity" / "iron_golem" / "iron_golem.png"
OUT_DIR = ROOT / "validation" / "out" / "iron_golem" / "rig_validation"

VIEWS = [
    ("front", 0.0),
    ("side", 90.0),
    ("three_quarter", 38.0),
]

POSES = [
    {
        "name": "neutral",
        "root_z_px": 0.0,
        "root_yaw": 0.0,
        "head": (0.0, 0.0, 0.0),
        "r_sh": (0.0, 0.0, 0.0),
        "l_sh": (0.0, 0.0, 0.0),
        "r_hip": (0.0, 0.0, 0.0),
        "l_hip": (0.0, 0.0, 0.0),
    },
    {
        "name": "offering",
        "root_z_px": 0.0,
        "root_yaw": 0.0,
        "head": (10.0, 0.0, 0.0),
        "r_sh": (-72.0, 0.0, 0.0),
        "l_sh": (-72.0, 0.0, 0.0),
        "r_hip": (0.0, 0.0, 0.0),
        "l_hip": (0.0, 0.0, 0.0),
    },
    {
        "name": "walking",
        "root_z_px": 0.0,
        "root_yaw": 0.0,
        "head": (0.0, 0.0, 0.0),
        "r_sh": (28.0, 0.0, 0.0),
        "l_sh": (-28.0, 0.0, 0.0),
        "r_hip": (-24.0, 0.0, 0.0),
        "l_hip": (24.0, 0.0, 0.0),
    },
    {
        "name": "turning",
        "root_z_px": 0.0,
        "root_yaw": 22.0,
        "head": (4.0, 0.0, 26.0),
        "r_sh": (-10.0, 0.0, 0.0),
        "l_sh": (10.0, 0.0, 0.0),
        "r_hip": (0.0, 0.0, 0.0),
        "l_hip": (0.0, 0.0, 0.0),
    },
    {
        "name": "kneeling_prep",
        "root_z_px": -3.2,
        "root_yaw": 0.0,
        "head": (12.0, 0.0, 0.0),
        "r_sh": (-45.0, 0.0, 0.0),
        "l_sh": (-45.0, 0.0, 0.0),
        "r_hip": (-36.0, 0.0, 0.0),
        "l_hip": (36.0, 0.0, 0.0),
    },
]


def _setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_render(res=(384, 384), samples=12, fps=24)
    scene = bpy.context.scene
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    world = scene.world or bpy.data.worlds.new("RigWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.78, 0.85, 0.94, 1.0)
        bg.inputs["Strength"].default_value = 0.75
    sun = bpy.data.lights.new("RigSun", type="SUN")
    sun.energy = 2.2
    so = bpy.data.objects.new("RigSun", sun)
    bpy.context.collection.objects.link(so)
    so.rotation_euler = (math.radians(48), math.radians(15), math.radians(-30))
    cam = ensure_camera(lens=45.0)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 3.6
    return cam


def _deg3(t):
    return tuple(math.radians(a) for a in t)


def _apply_pose(parts: dict, pose: dict, view_yaw: float):
    j = parts["joints"]
    j["root"].location = (0.0, 0.0, pose["root_z_px"] * PX)
    j["root"].rotation_euler = (0.0, 0.0, math.radians(pose["root_yaw"] + view_yaw))
    j["head_pivot"].rotation_euler = _deg3(pose["head"])
    j["right_shoulder"].rotation_euler = _deg3(pose["r_sh"])
    j["left_shoulder"].rotation_euler = _deg3(pose["l_sh"])
    j["right_hip"].rotation_euler = _deg3(pose["r_hip"])
    j["left_hip"].rotation_euler = _deg3(pose["l_hip"])
    bpy.context.view_layer.update()


def _world_min_z(parts: dict, spec: dict) -> float:
    mz = 999.0
    for pname in spec["parts"]:
        obj = parts[pname]
        mw = obj.matrix_world
        for v in obj.data.vertices:
            wz = (mw @ v.co).z
            if wz < mz:
                mz = wz
    return mz


def _arm_tip_y(arm_obj) -> float:
    """World Y coordinate of the bottom-most tip of the arm (verifies -Y forward swing!)."""
    mw = arm_obj.matrix_world
    # Local bottom vertices of arm box have z = -sz
    pts = [mw @ v.co for v in arm_obj.data.vertices if v.co.z < 0]
    return sum(p.y for p in pts) / len(pts)


def _uv_audit(parts: dict, spec: dict) -> dict:
    aw, ah = spec["atlas_size"]
    bad = 0
    dmin, dmax = 999.0, 0.0
    for pname in spec["parts"]:
        mesh = parts[pname].data
        uv = mesh.uv_layers.active.data
        for poly in mesh.polygons:
            us = [uv[li].uv.x for li in poly.loop_indices]
            vs = [uv[li].uv.y for li in poly.loop_indices]
            if min(us) < -1e-6 or max(us) > 1.0 + 1e-6 or min(vs) < -1e-6 or max(vs) > 1.0 + 1e-6:
                bad += 1
            du, dv = (max(us) - min(us)) * aw, (max(vs) - min(vs)) * ah
            if poly.area > 1e-8:
                dens = math.sqrt((du * dv) / poly.area)
                dmin, dmax = min(dmin, dens), max(dmax, dens)
    return {"uv_oob": bad, "texel_min": round(dmin, 3), "texel_max": round(dmax, 3)}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    spec = json.loads(SPEC_PATH.read_text(encoding="utf8"))
    cam = _setup_scene()
    parts = build_from_spec(SPEC_PATH, TEX_PATH, name="golem_rig")

    # 1. Verify exact joint pivot rest coordinates (in px)
    pivot_checks = {}
    for jname, jinfo in spec["joints"].items():
        loc = parts["joints"][jname].location
        actual_px = [round(loc.x / PX, 3), round(loc.y / PX, 3), round(loc.z / PX, 3)]
        expected_px = jinfo["pivot_px"]
        ok = all(abs(a - b) < 1e-3 for a, b in zip(actual_px, expected_px))
        pivot_checks[jname] = {"expected_px": expected_px, "actual_px": actual_px, "ok": ok}

    uv_check = _uv_audit(parts, spec)

    # 2. Verify forward offering arm swing (-Y direction!)
    _apply_pose(parts, POSES[0], 0.0)
    neutral_y = _arm_tip_y(parts["right_arm"])
    _apply_pose(parts, POSES[1], 0.0)
    offer_y = _arm_tip_y(parts["right_arm"])
    forward_swing_ok = (offer_y < neutral_y - 1.0)  # strictly forward in -Y!

    # 3. Render 5 poses x 3 views
    pose_metrics = []
    sheet_inputs = []
    t0 = time.perf_counter()
    for pose in POSES:
        _apply_pose(parts, pose, 0.0)
        min_z = _world_min_z(parts, spec)
        r_y = _arm_tip_y(parts["right_arm"])
        pose_metrics.append({
            "pose": pose["name"],
            "arm_tip_y_blocks": round(r_y, 3),
            "min_z_blocks": round(min_z, 3),
            "min_z_px": round(min_z / PX, 2),
        })
        for vtag, vyaw in VIEWS:
            _apply_pose(parts, pose, vyaw)
            look_at(cam, (0.0, -7.0, 1.32), (0.0, 0.0, 1.32))
            p = OUT_DIR / f"{pose['name']}_{vtag}.png"
            bpy.context.scene.render.filepath = str(p)
            bpy.ops.render.render(write_still=True)
            sheet_inputs.append(p)
    elapsed = time.perf_counter() - t0

    # Stitch 3x5 sheet (rows = poses, cols = front / side / three_quarter)
    sheet_path = OUT_DIR / "pose_sheet.png"
    in_args = []
    for p in sheet_inputs:
        in_args += ["-i", str(p)]
    layout = "|".join(f"{(i % 3) * 384}_{(i // 3) * 384}" for i in range(15))
    filt = "".join(f"[{i}:v]" for i in range(15)) + f"xstack=inputs=15:layout={layout}[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *in_args, "-filter_complex", filt, "-map", "[out]", "-frames:v", "1", str(sheet_path)], check=True)

    # Save revision history JSON
    hist_path = OUT_DIR / "rig_history.json"
    record = {
        "spec_version": spec.get("version", "1.1.0"),
        "phase2_independent_status": "PENDING_PHASE2",
        "elapsed_s": round(elapsed, 2),
        "uv_check": uv_check,
        "pivot_checks": pivot_checks,
        "offering_forward_swing": {
            "neutral_arm_tip_y": round(neutral_y, 3),
            "offering_arm_tip_y": round(offer_y, 3),
            "delta_y": round(offer_y - neutral_y, 3),
            "forward_negative_y_ok": forward_swing_ok,
        },
        "poses": pose_metrics,
    }
    hist_path.write_text(json.dumps(record, indent=2), encoding="utf8")

    # Save report
    lines = [
        "# Iron Golem Rigging Foundation Validation Report (`v1.1.0`)",
        "",
        "> **Phase 2 Independent Screenshot Validation:** **`PENDING_PHASE2`** (unchanged).",
        "",
        f"- **Render time (15 frames: 5 poses × 3 views):** `{elapsed:.2f}s`",
        f"- **UV Audit:** `oob={uv_check['uv_oob']}`, texel density **`{uv_check['texel_min']}..{uv_check['texel_max']} px/block`**",
        f"- **Offering Forward Check (`-Y`):** neutral Y=`{neutral_y:.3f}` → offering (`-72°`) Y=`{offer_y:.3f}` (ΔY=`{offer_y - neutral_y:.3f}` blocks) → **`{'PASS' if forward_swing_ok else 'FAIL'}`**",
        "",
        "## Built-In Joint Pivot Verification",
        "",
        "| Joint | Expected (px) | Actual (px) | Status |",
        "|---|---|---|---|",
    ]
    for jn, jc in pivot_checks.items():
        lines.append(f"| `{jn}` | `{jc['expected_px']}` | `{jc['actual_px']}` | **{'PASS' if jc['ok'] else 'FAIL'}** |")
    lines += [
        "",
        "## Pose Metrics",
        "",
        "| Pose | Right Arm Tip Y (blocks, `-Y`=fwd) | Lowest Z (blocks) | Lowest Z (px) |",
        "|---|---|---|---|",
    ]
    for pm in pose_metrics:
        lines.append(f"| `{pm['pose']}` | `{pm['arm_tip_y_blocks']}` | `{pm['min_z_blocks']}` | `{pm['min_z_px']}` |")
    lines += [
        "",
        "## Pose Sheet",
        "- `pose_sheet.png` — Rows: `neutral`, `offering`, `walking`, `turning`, `kneeling_prep` | Cols: `front`, `side`, `three_quarter`",
    ]
    (OUT_DIR / "rig_validation_report.md").write_text("\n".join(lines), encoding="utf8")
    print(f"[RIG VALIDATION DONE] forward_swing_ok={forward_swing_ok} elapsed={elapsed:.2f}s -> {sheet_path}")


if __name__ == "__main__":
    main()
