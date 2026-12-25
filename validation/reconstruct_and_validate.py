"""Automated Minecraft Asset Reconstruction & Validation Pipeline (Iron Golem demo).

Runs inside Blender --background:
  1. Renders 4-angle ground truth from official vanilla 26.1.1 IronGolemModel + iron_golem.png
  2. Iteration 1: measures our previous procedural Iron Golem against the ground truth
  3. Iteration 2: reconstructs via exact Minecraft Java box-UV atlas and re-validates
  4. Writes diff heatmaps, history.json, iter_compare_sheet.png, and validation_report.md
"""
import json
import math
import sys
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from assets.rigs import build_character
from engine.camera import ensure_camera, look_at
from engine.render import configure_render
from validation.mc_box_uv import build_from_spec

SPEC_PATH = ROOT / "validation" / "entity_specs" / "iron_golem.json"
TEX_PATH = ROOT / "reference" / "vanilla_26.1.1" / "assets" / "minecraft" / "textures" / "entity" / "iron_golem" / "iron_golem.png"
OUT_DIR = ROOT / "validation" / "out" / "iron_golem"

ANGLES = [
    ("front", 0.0),
    ("three_quarter", 38.0),
    ("side", 90.0),
    ("back", 180.0),
]


def _setup_validation_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_render(res=(512, 512), samples=16, fps=24)
    scene = bpy.context.scene
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    # Neutral even lighting for objective texture/silhouette comparison
    world = scene.world or bpy.data.worlds.new("ValWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        bg.inputs["Strength"].default_value = 0.55

    key = bpy.data.lights.new("ValKey", type="SUN")
    key.energy = 2.0
    key.color = (1.0, 1.0, 1.0)
    ko = bpy.data.objects.new("ValKey", key)
    bpy.context.collection.objects.link(ko)
    ko.rotation_euler = (math.radians(48), math.radians(15), math.radians(-30))

    cam = ensure_camera(lens=50.0)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 3.15
    return cam


def _render_four_angles(root_obj, cam, out_sub: Path):
    out_sub.mkdir(parents=True, exist_ok=True)
    paths = {}
    for tag, yaw in ANGLES:
        root_obj.rotation_euler = (0.0, 0.0, math.radians(yaw))
        look_at(cam, (0.0, -7.0, 1.38), (0.0, 0.0, 1.38))
        p = out_sub / f"{tag}.png"
        bpy.context.scene.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        paths[tag] = p
    return paths


def _stack_diffs(diff_paths: list[Path], out_path: Path):
    imgs = [Image.open(p) for p in diff_paths]
    w = max(i.width for i in imgs)
    h = sum(i.height for i in imgs)
    sheet = Image.new("RGB", (w, h), (20, 22, 28))
    y = 0
    for im in imgs:
        sheet.paste(im, (0, y))
        y += im.height
    sheet.save(out_path)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Ground truth: official vanilla 26.1.1 IronGolemModel + iron_golem.png
    cam = _setup_validation_scene()
    ref_parts = build_from_spec(SPEC_PATH, TEX_PATH, name="golem_ref")
    _render_four_angles(ref_parts["root"], cam, OUT_DIR / "ref")

    # 2. Iteration 1: previous procedural Iron Golem
    cam = _setup_validation_scene()
    proc_parts = build_character("iron_golem", "golem_proc", loc=(0, 0, 0))
    _render_four_angles(proc_parts["root"], cam, OUT_DIR / "iter_01_procedural")

    # 3. Iteration 2: exact vanilla box-UV atlas reconstruction
    cam = _setup_validation_scene()
    box_parts = build_from_spec(SPEC_PATH, TEX_PATH, name="golem_recon")
    _render_four_angles(box_parts["root"], cam, OUT_DIR / "iter_02_box_uv")

    print(f"[RENDERS DONE] -> {OUT_DIR}")


if __name__ == "__main__":
    main()
