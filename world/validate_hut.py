"""Render a 4-angle close-up inspection sheet of the authentic vanilla Minecraft village hut."""
import math
import subprocess
import sys
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine.camera import ensure_camera, wide
from engine.render import configure_render
from engine.shaders import apply_shader_pack
from world.biomes import get_biome
from world.structures import build_house
from world.vanilla_mats import make_vanilla_poppy, vanilla_block_mat
from assets.props import _box_mesh

OUT_DIR = ROOT / "world" / "out" / "hut_check"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_render(res=(640, 480), samples=16, fps=24)

    # Small grass ground patch
    m_g = vanilla_block_mat("grass_top", "mat_h_gt")
    g_mesh = _box_mesh("hut_ground", (16.0, 16.0, 0.2), uv_tile=True)
    go = bpy.data.objects.new("Ground", g_mesh)
    bpy.context.scene.collection.objects.link(go)
    go.location = (0, 0, -0.1)
    go.data.materials.append(m_g)

    biome = get_biome("plains")
    build_house("vanilla_plains_hut", (0, 0), base_z=0, dims=(5, 5, 4), biome=biome, snow_cap=False)
    make_vanilla_poppy("DoorPoppyL", loc=(-1.4, -3.2, 0.0), scale=0.95, glow=0.55)
    make_vanilla_poppy("DoorPoppyR", loc=(1.5, -3.1, 0.0), scale=0.95, glow=0.55)

    apply_shader_pack(preset="golden_hour", quality="preview", t=0.6)
    cam = ensure_camera(lens=32.0)

    angles = [
        ("front", -12.0, 14.0, 11.2),
        ("three_quarter", -38.0, 18.0, 12.2),
        ("side", -90.0, 14.0, 11.5),
        ("back", 150.0, 20.0, 12.2),
    ]
    paths = []
    for tag, az, el, dist in angles:
        wide(cam, (0, 0, 2.8), dist=dist, az_deg=az, el_deg=el, lens=32.0)
        p = OUT_DIR / f"hut_{tag}.png"
        bpy.context.scene.render.filepath = str(p)
        bpy.ops.render.render(write_still=True)
        paths.append(p)

    sheet = OUT_DIR / "vanilla_hut_4angle.png"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-i", str(paths[0]), "-i", str(paths[1]), "-i", str(paths[2]), "-i", str(paths[3]),
        "-filter_complex", "[0:v][1:v]hstack=inputs=2[top];[2:v][3:v]hstack=inputs=2[bot];[top][bot]vstack=inputs=2[out]",
        "-map", "[out]", "-frames:v", "1", str(sheet),
    ], check=True)
    print(f"[HUT CHECK DONE] -> {sheet}")


if __name__ == "__main__":
    main()
