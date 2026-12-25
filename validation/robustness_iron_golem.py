"""Reconstruction Robustness Test for Iron Golem (NOT independent validation!).

Checks:
  1. 16 viewing angles (0..337.5 deg in 22.5 deg steps) turntable
  2. Programmatic mesh/UV audit (face count, UV bounds, degenerate UVs, texel density)
  3. 3 arm/head poses (neutral, offering arms forward +72 deg, walk swing) using shoulder pivots
  4. 3 lighting presets (morning, night, poppy) WITHOUT modifying the golem's material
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

from engine.camera import ensure_camera, look_at
from engine.render import configure_render
from engine.shaders import apply_shader_pack
from validation.mc_box_uv import build_from_spec, PX

SPEC_PATH = ROOT / "validation" / "entity_specs" / "iron_golem.json"
TEX_PATH = ROOT / "reference" / "vanilla_26.1.1" / "assets" / "minecraft" / "textures" / "entity" / "iron_golem" / "iron_golem.png"
OUT_DIR = ROOT / "validation" / "out" / "iron_golem" / "robustness"


def _audit_uv_and_geom(parts: dict, spec: dict) -> list[dict]:
    """Programmatically verify every box part has 6 faces, valid UVs, and uniform texel density."""
    aw, ah = spec["atlas_size"]
    findings = []
    for pname, pinfo in spec["parts"].items():
        obj = parts[pname]
        mesh = obj.data
        uv_layer = mesh.uv_layers.active.data
        face_count = len(mesh.polygons)
        oob = 0
        degen = 0
        densities = []
        for poly in mesh.polygons:
            us = [uv_layer[li].uv.x for li in poly.loop_indices]
            vs = [uv_layer[li].uv.y for li in poly.loop_indices]
            if min(us) < -1e-6 or max(us) > 1.0 + 1e-6 or min(vs) < -1e-6 or max(vs) > 1.0 + 1e-6:
                oob += 1
            du = (max(us) - min(us)) * aw
            dv = (max(vs) - min(vs)) * ah
            if du < 1e-3 or dv < 1e-3:
                degen += 1
            # World face area vs atlas pixel area
            px_area = du * dv
            world_area = poly.area
            if world_area > 1e-8:
                densities.append(math.sqrt(px_area / world_area))  # ideal = 16.0 px/block
        d_min, d_max = (min(densities), max(densities)) if densities else (0.0, 0.0)
        status = "PASS" if (face_count == 6 and oob == 0 and degen == 0 and abs(d_min - 16.0) < 0.05 and abs(d_max - 16.0) < 0.05) else "FAIL"
        findings.append({
            "part": pname,
            "faces": face_count,
            "uv_oob": oob,
            "uv_degenerate": degen,
            "texel_density_min": round(d_min, 3),
            "texel_density_max": round(d_max, 3),
            "status": status,
        })
    return findings


def _attach_shoulder_pivot(arm_obj, root_obj, shoulder_z_px=31.0):
    """Wrap an arm box in an empty at the shoulder joint so pose rotations swing naturally."""
    piv = bpy.data.objects.new(f"{arm_obj.name}_shoulder", None)
    bpy.context.collection.objects.link(piv)
    piv.parent = root_obj
    arm_loc = arm_obj.location.copy()
    piv.location = (arm_loc.x, arm_loc.y, shoulder_z_px * PX)
    arm_obj.parent = piv
    arm_obj.location = (0.0, 0.0, arm_loc.z - shoulder_z_px * PX)
    return piv


def _neutral_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_render(res=(384, 384), samples=12, fps=24)
    scene = bpy.context.scene
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0
    world = scene.world or bpy.data.worlds.new("RobWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.76, 0.84, 0.94, 1.0)
        bg.inputs["Strength"].default_value = 0.72
    key = bpy.data.lights.new("RobSun", type="SUN")
    key.energy = 2.4
    ko = bpy.data.objects.new("RobSun", key)
    bpy.context.collection.objects.link(ko)
    ko.rotation_euler = (math.radians(48), math.radians(15), math.radians(-30))
    cam = ensure_camera(lens=42.0)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 3.2
    return cam


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tt_dir = OUT_DIR / "turntable_16"
    tt_dir.mkdir(parents=True, exist_ok=True)
    pl_dir = OUT_DIR / "poses_lighting"
    pl_dir.mkdir(parents=True, exist_ok=True)

    spec = json.loads(SPEC_PATH.read_text(encoding="utf8"))

    # 1. 16-angle turntable + programmatic UV/geometry audit
    cam = _neutral_scene()
    parts = build_from_spec(SPEC_PATH, TEX_PATH, name="golem_rob")
    audit = _audit_uv_and_geom(parts, spec)
    tt_paths = []
    t0 = time.perf_counter()
    for i in range(16):
        yaw = i * 22.5
        parts["root"].rotation_euler = (0.0, 0.0, math.radians(yaw))
        look_at(cam, (0.0, -7.0, 1.38), (0.0, 0.0, 1.38))
        p = tt_dir / f"angle_{i:02d}_{int(yaw):03d}.png"
        bpy.context.scene.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        tt_paths.append(p)
    tt_time = time.perf_counter() - t0

    # 2. Poses (idle, offering arms forward +72 deg, walk swing)
    r_sh = _attach_shoulder_pivot(parts["right_arm"], parts["root"])
    l_sh = _attach_shoulder_pivot(parts["left_arm"], parts["root"])
    parts["root"].rotation_euler = (0.0, 0.0, math.radians(28.0))
    look_at(cam, (0.0, -7.0, 1.38), (0.0, 0.0, 1.38))

    poses = [
        ("pose_neutral", (0, 0, 0), (0, 0, 0)),
        ("pose_offer", (math.radians(72), 0, 0), (math.radians(72), 0, 0)),
        ("pose_walk_swing", (math.radians(32), 0, 0), (math.radians(-32), 0, 0)),
    ]
    pose_paths = []
    for tag, r_rot, l_rot in poses:
        r_sh.rotation_euler = r_rot
        l_sh.rotation_euler = l_rot
        p = pl_dir / f"{tag}.png"
        bpy.context.scene.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        pose_paths.append(p)

    # 3. 3 lighting presets WITHOUT modifying golem material
    r_sh.rotation_euler = (0, 0, 0)
    l_sh.rotation_euler = (0, 0, 0)
    orig_mat_name = parts["material"].name
    light_paths = []
    for preset in ("morning", "night", "poppy"):
        apply_shader_pack(preset=preset, quality="preview", t=0.5, poppy_loc=(0.0, -1.2, 1.2))
        # Ensure neutral camera stays fixed on golem
        look_at(cam, (0.0, -7.0, 1.38), (0.0, 0.0, 1.38))
        p = pl_dir / f"light_{preset}.png"
        bpy.context.scene.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        light_paths.append(p)

    mat_unchanged = (parts["body"].data.materials[0].name == orig_mat_name)

    # Stitch 4x4 turntable sheet via ffmpeg
    tt_sheet = OUT_DIR / "turntable_16_sheet.png"
    inputs = []
    for p in tt_paths:
        inputs += ["-i", str(p)]
    layout = "|".join(f"{(i % 4) * 384}_{(i // 4) * 384}" for i in range(16))
    filt = "".join(f"[{i}:v]" for i in range(16)) + f"xstack=inputs=16:layout={layout}[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", filt, "-map", "[out]", "-frames:v", "1", str(tt_sheet)], check=True)

    # Stitch 3x2 pose + lighting sheet via ffmpeg
    pl_sheet = OUT_DIR / "poses_and_lighting_sheet.png"
    pl_in = []
    for p in pose_paths + light_paths:
        pl_in += ["-i", str(p)]
    pl_layout = "0_0|384_0|768_0|0_384|384_384|768_384"
    pl_filt = "".join(f"[{i}:v]" for i in range(6)) + f"xstack=inputs=6:layout={pl_layout}[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *pl_in, "-filter_complex", pl_filt, "-map", "[out]", "-frames:v", "1", str(pl_sheet)], check=True)

    # Report
    all_pass = all(a["status"] == "PASS" for a in audit)
    lines = [
        "# Iron Golem Reconstruction Robustness Test (NOT Independent Validation)",
        "",
        "> **Scope:** Internal reconstruction integrity check (16-angle turntable, UV/geometry audit, shoulder-pivot pose tests, and lighting tests without material changes). **This is NOT Phase 2 independent in-game screenshot validation.**",
        "",
        f"- **16-angle turntable render time:** `{tt_time:.2f}s` total (`{tt_time/16:.2f}s/frame`)",
        f"- **Original material preserved across lighting tests:** `{mat_unchanged}` (`{orig_mat_name}`)",
        f"- **Programmatic UV/Geometry Audit:** **`{'ALL PASS' if all_pass else 'FAILURES FOUND'}`**",
        "",
        "## Per-Part UV & Geometry Audit",
        "",
        "| Part | Faces | UV Out-of-Bounds | Degenerate UVs | Texel Density (min..max px/block) | Status |",
        "|---|---|---|---|---|---|",
    ]
    for a in audit:
        lines.append(
            f"| `{a['part']}` | {a['faces']} | {a['uv_oob']} | {a['uv_degenerate']} | "
            f"{a['texel_density_min']}..{a['texel_density_max']} | **{a['status']}** |"
        )
    lines += [
        "",
        "## Visual Sheets",
        "- `turntable_16_sheet.png` — 16 angles (`0°` to `337.5°` in `22.5°` steps)",
        "- `poses_and_lighting_sheet.png` — Top row: `neutral`, `offer (+72° arms)`, `walk swing`; Bottom row: `morning`, `night`, `poppy`",
        "",
        "## Known Note",
        "- `mc_box_uv.py` creates arm boxes centered at mid-limb; the pose test wrapped them in shoulder-pivot empties (`z = 31 px`) so arm rotations swing naturally from the shoulder. Add built-in joint pivots to `mc_box_uv.py` before animation.",
    ]
    rep = OUT_DIR / "robustness_report.md"
    rep.write_text("\n".join(lines), encoding="utf8")
    print(f"[ROBUSTNESS DONE] all_pass={all_pass} tt_time={tt_time:.2f}s -> {rep}")


if __name__ == "__main__":
    main()
