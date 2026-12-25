"""Validate the 16-chunk-scale environment-only world (NO characters) across 6 key views + 360 horizon."""
import json
import subprocess
import sys
import time
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from engine.camera import ensure_camera, look_at, wide
from engine.render import configure_render, query_vram_mb
from engine.shaders import apply_shader_pack
from world.world_16chunk import build_16chunk_world

OUT_DIR = ROOT / "world" / "out" / "world_16chunk"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_render(res=(800, 450), samples=14, fps=24)

    t0 = time.perf_counter()
    stats = build_16chunk_world(seed=77)
    build_s = time.perf_counter() - t0

    # Gentle warm morning BSL atmosphere fading horizon into sky
    apply_shader_pack(preset="morning", quality="preview", t=0.5)
    cam = ensure_camera(lens=28.0)
    cam.data.clip_end = 600.0

    views = [
        ("ground_village",    (-1.5, -13.0, 2.2), (0.0, 12.0, 4.5), 28.0),
        ("elevated_village",  (-18.0, -24.0, 16.0), (0.0, 14.0, 5.0), 26.0),
        ("wide_establishing", (-24.0, -34.0, 12.0), (0.0, 26.0, 10.0), 24.0),
        ("hero_to_mid",       (6.0, -10.0, 3.8), (10.0, 34.0, 11.0), 28.0),
        ("mid_to_horizon",    (0.0, -16.0, 24.0), (0.0, 90.0, 6.0), 24.0),
        ("horizon_back_360",  (0.0, 16.0, 12.0), (0.0, -90.0, 2.0), 24.0),
    ]
    paths = []
    rtimes = {}
    for tag, loc, tgt, lens in views:
        cam.data.lens = lens
        look_at(cam, loc, tgt)
        p = OUT_DIR / f"{tag}.png"
        bpy.context.scene.render.filepath = str(p)
        tr = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        rtimes[tag] = round(time.perf_counter() - tr, 2)
        paths.append(p)
        print(f"[W16] {tag} {rtimes[tag]}s")

    vram = query_vram_mb()

    sheet = OUT_DIR / "world_16chunk_sheet.png"
    ins = []
    for p in paths:
        ins += ["-i", str(p)]
    layout = "|".join(f"{(i % 2) * 800}_{(i // 2) * 450}" for i in range(6))
    filt = "".join(f"[{i}:v]" for i in range(6)) + f"xstack=inputs=6:layout={layout}[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", filt, "-map", "[out]", "-frames:v", "1", str(sheet)], check=True)

    rep = {
        "build_s": round(build_s, 2),
        "vram_post_render": vram,
        "render_times_s": rtimes,
        **stats,
    }
    (OUT_DIR / "world_16chunk_report.json").write_text(json.dumps(rep, indent=2), encoding="utf8")
    print(f"[W16 DONE] build={build_s:.2f}s objs={stats['blender_objects']} vram={vram} -> {sheet}")


if __name__ == "__main__":
    main()
