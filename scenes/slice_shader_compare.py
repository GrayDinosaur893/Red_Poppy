"""Render the same golden-hour voxel test frame with shaders OFF vs ON (preview) side by side."""
import subprocess
import sys
import time
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from assets.props import make_box_obj, make_grass_block, make_red_poppy, pixel_mat
from assets.rigs import build_character
from engine.camera import ensure_camera, look_at
from engine.render import configure_render, query_vram_mb
from engine.shaders import apply_shader_pack, make_water_material, apply_wind_sway


def _build_scene(quality: str, t: float = 1.2):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    engine = configure_render(res=(960, 540), samples=16, fps=24)

    # Terrain strip + distant mountain silhouettes + water stream
    m_grass = pixel_mat("grass_top")
    m_cobble = pixel_mat("cobble")
    m_snow = pixel_mat("snow")
    m_leaves = pixel_mat("leaves")

    make_box_obj("Ground", (24.0, 24.0, 0.2), m_grass, (0.0, 0.0, -0.1), uv_tile=True)
    make_grass_block("HeroBlock", loc=(-2.8, 0.8, 0.5), size=1.0)

    # Blocky tree on left to cast god rays in golden_hour
    make_box_obj("TreeTrunk", (0.7, 0.7, 3.2), pixel_mat("dirt"), (-4.8, 2.2, 1.6), uv_tile=True)
    foliage = [
        make_box_obj("Leaves1", (2.6, 2.6, 1.6), m_leaves, (-4.8, 2.2, 3.8), uv_tile=True),
        make_box_obj("Leaves2", (1.8, 1.8, 1.2), m_leaves, (-4.8, 2.2, 5.0), uv_tile=True),
    ]

    # Distant low-detail snowy mountain silhouettes
    for idx, (mx, my, mh, ms) in enumerate(((-9.0, 14.0, 7.0, 4.5), (-3.0, 16.5, 9.5, 5.5), (4.5, 15.0, 8.2, 5.0), (10.0, 14.5, 6.2, 4.0))):
        make_box_obj(f"MtnBase_{idx}", (ms, ms, mh), m_cobble, (mx, my, mh * 0.5), uv_tile=True)
        make_box_obj(f"MtnSnow_{idx}", (ms * 0.82, ms * 0.82, mh * 0.28), m_snow, (mx, my, mh + mh * 0.14), uv_tile=True)

    # Stream water strip with animated ripples
    w_mat = make_water_material(t=t, quality=quality)
    make_box_obj("StreamWater", (14.0, 2.2, 0.12), w_mat, (0.0, -1.8, 0.02))

    # Characters + glowing poppy (crimson glow tuned to 1.45 so it stays deep red)
    baby = build_character("baby_villager", "baby", loc=(-1.6, 0.2, 0.0), yaw_deg=-15.0)
    golem = build_character("iron_golem", "golem", loc=(0.6, 0.6, 0.0), yaw_deg=12.0)
    poppy = make_red_poppy("HeroPoppy", loc=(-0.75, -0.1, 0.0), scale=1.25, glow=1.45 if quality != "off" else 0.12)
    apply_wind_sway(foliage + [poppy], t=t, amp_deg=3.5, freq=0.9)

    cam = ensure_camera(lens=34.0)
    look_at(cam, (-0.5, -7.2, 2.3), (-0.4, 0.5, 1.55))

    apply_shader_pack(
        preset="golden_hour",
        quality=quality,
        t=t,
        poppy_loc=(-0.75, -0.1, 0.65),
        is_closeup=False,
    )
    return engine


def main():
    out_dir = ROOT / "out" / "shader_compare"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}

    for q in ("off", "preview"):
        engine = _build_scene(quality=q, t=1.2)
        out_path = out_dir / f"shaders_{q}.png"
        bpy.context.scene.render.filepath = str(out_path)
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        vram = query_vram_mb()
        results[q] = (dt, vram, out_path)
        print(f"[SHADER_{q.upper()}] engine={engine} time={dt:.2f}s vram={vram} -> {out_path}")

    side_by_side = out_dir / "shader_compare_off_vs_on.png"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-i", str(results["off"][2]),
        "-i", str(results["preview"][2]),
        "-filter_complex", "[0:v][1:v]hstack=inputs=2[out]",
        "-map", "[out]", "-frames:v", "1", str(side_by_side),
    ], check=True)
    print(f"[COMPARE] saved -> {side_by_side}")


if __name__ == "__main__":
    main()
