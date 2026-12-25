"""Step 2: Turnaround sheet for baby_villager, iron_golem, and zombie (4 angles)."""
import math
import sys
import time
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from assets.props import make_box_obj, make_red_poppy, pixel_mat
from assets.rigs import build_character
from engine.lighting import apply_preset
from engine.camera import ensure_camera, look_at
from engine.render import configure_render, query_vram_mb


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    engine = configure_render(res=(960, 540), samples=16, fps=24)

    # Neutral stage floor
    m_floor = pixel_mat("cobble", roughness=0.92)
    make_box_obj("StageFloor", (18.0, 12.0, 0.2), m_floor, (0.0, 0.0, -0.1), uv_tile=True)

    apply_preset("morning")
    cam = ensure_camera(lens=38.0)

    out_dir = ROOT / "out" / "turnaround"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Characters spaced cleanly left -> center -> right with red poppy next to baby villager
    baby = build_character("baby_villager", "baby", loc=(-2.2, 0.0, 0.0))
    golem = build_character("iron_golem", "golem", loc=(0.0, 0.0, 0.0))
    zombie = build_character("zombie", "zombie", loc=(2.3, 0.0, 0.0))
    # Zombie arms raised slightly forward so silhouette reads unmistakably
    zombie["arm_l"].rotation_euler = (math.radians(82), 0.0, 0.0)
    zombie["arm_r"].rotation_euler = (math.radians(82), 0.0, 0.0)
    poppy = make_red_poppy("PoppyRef", loc=(-1.45, -0.25, 0.0), scale=1.0, glow=0.25)

    angles = [
        ("front", 0.0, (0.0, -7.8, 2.0)),
        ("three_quarter", 38.0, (0.0, -7.8, 2.1)),
        ("side", 90.0, (0.0, -7.8, 2.0)),
        ("back", 180.0, (0.0, -7.8, 2.0)),
    ]

    for tag, yaw, cam_loc in angles:
        for rig in (baby, golem, zombie):
            rig["root"].rotation_euler = (0.0, 0.0, math.radians(yaw))
        look_at(cam, cam_loc, (0.0, 0.0, 1.45))
        path = out_dir / f"turnaround_{tag}.png"
        bpy.context.scene.render.filepath = str(path)
        t0 = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        dt = time.perf_counter() - t0
        print(f"[TURNAROUND] {tag} engine={engine} time={dt:.2f}s vram={query_vram_mb()}")


if __name__ == "__main__":
    main()
