"""Step 1: One 16x16 textured test block — reports VRAM and render time per frame."""
import sys
import time
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from assets.props import make_grass_block, make_box_obj, pixel_mat
from engine.lighting import apply_preset
from engine.camera import ensure_camera, wide
from engine.render import configure_render, query_vram_mb


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    engine = configure_render(res=(960, 540), samples=16, fps=24)

    # Simple ground plane so shadows read clearly
    m_path = pixel_mat("path")
    make_box_obj("Ground", (12.0, 12.0, 0.2), m_path, (0.0, 0.0, -0.1))

    # One hero test block
    make_grass_block("TestGrassBlock", loc=(0.0, 0.0, 0.5), size=1.0)

    apply_preset("morning")
    cam = ensure_camera(lens=42.0)
    wide(cam, (0.0, 0.0, 0.55), dist=3.4, az_deg=-35.0, el_deg=26.0, lens=42.0)

    out_path = ROOT / "out" / "step1_test_block.png"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(out_path)

    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    dt = time.perf_counter() - t0
    vram = query_vram_mb()

    print(f"[STEP1] engine={engine} res=960x540 time={dt:.2f}s vram_used_total={vram}")
    print(f"[STEP1] saved -> {out_path}")


if __name__ == "__main__":
    main()
