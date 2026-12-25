"""Production Video Strip Renderer — renders ONE continuous shot MP4 from shot_configs/<scene>.json.

Reuses existing working modules:
  - world/composer.py
  - validation/mc_box_uv.py
  - animation/adapter.py + animation/motions.py
  - camera_system/rig.py + camera_system/effects.py
  - engine/render.py + engine/anim.py

NO audio generation here. Outputs H.264 MP4 + frame QC sheet.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from animation.adapter import UniversalRigAdapter, load_profile
from animation.motions import sample_motion
from camera_system.effects import apply_cinematic_pass
from camera_system.rig import CinematicCameraRig
from engine.anim import lerp, smoothstep
from engine.render import configure_render
from validation.mc_box_uv import build_from_spec
from world.backdrop import build_full_backdrop
from world.biomes import get_biome
from world.composer import build_environment
from world.terrain import TerrainMap
from world.vanilla_mats import make_vanilla_item_prop, make_vanilla_poppy


def _parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--shot", required=True)
    ap.add_argument("--res", default="960x540")
    ap.add_argument("--samples", type=int, default=12)
    ap.add_argument("--quality", default="preview")
    ap.add_argument("--mode", choices=["preview", "final"], default="preview")
    return ap.parse_args(argv)


def main():
    args = _parse_args()
    cfg = json.loads(Path(args.config).read_text(encoding="utf8"))
    scene_id = cfg["scene_id"]
    fps = int(cfg.get("fps", 24))
    shot = next(s for s in cfg["shots"] if s["shot_id"] == args.shot)

    rx, ry = (int(v) for v in args.res.lower().split("x"))
    dur = float(shot["duration_s"])
    n_frames = max(1, int(round(dur * fps)))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_render(res=(rx, ry), samples=args.samples, fps=fps)

    # Compute automatic actor/camera keep-clear corridor so no rock/tree ever overlaps or hides characters
    keep_clear: set[tuple[int, int]] = set()
    for a in shot.get("actors", []):
        pts = []
        if "waypoints" in a:
            pts = [wp["pos"] for wp in a["waypoints"]]
        else:
            pts = [a["start_pos"], a.get("end_pos", a["start_pos"])]
        for i in range(len(pts)):
            p0 = pts[i]
            p1 = pts[i + 1] if i + 1 < len(pts) else p0
            steps = max(4, int(max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1])) * 2))
            for s in range(steps + 1):
                uu = s / steps
                cx = int(round(lerp(p0[0], p1[0], uu)))
                cy = int(round(lerp(p0[1], p1[1], uu)))
                for dx in range(-2, 3):
                    for dy in range(-2, 3):
                        keep_clear.add((cx + dx, cy + dy))

    # Build approved vanilla environment + full panoramic backdrop (skip flat skirt on carved river!)
    env_cfg_path = ROOT / shot["env_config"]
    env_cfg = json.loads(env_cfg_path.read_text(encoding="utf8"))
    build_environment(env_cfg_path, quality=args.quality, t=0.0, keep_clear=keep_clear)
    if shot.get("use_backdrop", "forest_river" not in shot["env_config"]):
        build_full_backdrop(seed=77)

    auto_ground = bool(shot.get("auto_ground", "forest_river" in shot["env_config"]))
    tmap = TerrainMap(env_cfg, get_biome(env_cfg.get("biome", "plains"))) if auto_ground else None

    def _gz(x: float, y: float, z_fallback: float) -> float:
        if tmap is None:
            return z_fallback
        return float(tmap.height_at(int(round(x)), int(round(y)))) + z_fallback

    # Spawn actors using approved box-UV rigs + UniversalRigAdapter
    actors = {}
    for a in shot.get("actors", []):
        prof = load_profile(a["id"])
        sx, sy, sz = a["start_pos"] if "start_pos" in a else a["waypoints"][0]["pos"]
        rig = build_from_spec(
            ROOT / prof["spec"],
            ROOT / prof["texture"],
            name=a["name"],
            loc=(sx, sy, _gz(sx, sy, sz)),
        )
        actors[a["name"]] = (UniversalRigAdapter(rig, prof), a, prof)

    # Spawn props (poppy, bone, sweet_berries, bread) with optional motion tweening
    props = []
    for pr in shot.get("props", []):
        p0 = pr.get("start_pos", pr.get("pos", [0.0, 0.0, 0.0]))
        p1 = pr.get("end_pos", p0)
        loc0 = (p0[0], p0[1], _gz(p0[0], p0[1], p0[2]) if pr.get("auto_ground", False) else p0[2])
        if pr["type"] == "poppy":
            obj = make_vanilla_poppy(pr["name"], loc=loc0, scale=float(pr.get("scale", 1.0)), glow=float(pr.get("glow", 0.7)))
        else:
            obj = make_vanilla_item_prop(
                pr["type"], pr["name"], loc=loc0,
                scale=float(pr.get("scale", 1.0)),
                yaw_deg=float(pr.get("yaw_deg", 0.0)),
                pitch_deg=float(pr.get("pitch_deg", 0.0)),
                glow=float(pr.get("glow", 0.14)),
            )
        props.append((obj, pr, p0, p1))

    # Apply BSL-matched shader preset once for shot consistency
    cam_cfg = shot["camera"]
    cam_rig = CinematicCameraRig()
    apply_cinematic_pass(
        preset=shot["lighting"],
        quality=args.quality,
        t=0.0,
        is_closeup=(cam_cfg["composition"] in ("close_up", "extreme_close_up")),
    )

    frame_dir = ROOT / "production" / "previews" / "_frames" / shot["shot_id"]
    frame_dir.mkdir(parents=True, exist_ok=True)
    for old in frame_dir.glob("*.png"):
        old.unlink()

    t_start = time.perf_counter()
    for fi in range(n_frames):
        u = fi / max(1, n_frames - 1)
        t_local = fi / fps

        # Update actors deterministically from t_local (supports motion_phases + waypoints)
        for aname, (ad, acfg, prof) in actors.items():
            wps = acfg.get("waypoints")
            if wps and len(wps) >= 2:
                # Find active segment
                seg = wps[-1]
                pos = wps[-1]["pos"]
                yaw = float(wps[-1].get("yaw_deg", acfg.get("yaw_deg", 0.0)))
                motion = wps[-1].get("motion", acfg.get("motion", "idle"))
                for idx in range(len(wps) - 1):
                    w0, w1 = wps[idx], wps[idx + 1]
                    if w0["u"] <= u <= w1["u"]:
                        lu = (u - w0["u"]) / max(1e-6, w1["u"] - w0["u"])
                        slu = smoothstep(lu, 0.0, 1.0)
                        pos = [lerp(w0["pos"][k], w1["pos"][k], slu) for k in range(3)]
                        yaw = lerp(float(w0.get("yaw_deg", 0.0)), float(w1.get("yaw_deg", 0.0)), slu)
                        motion = w0.get("motion", acfg.get("motion", "idle"))
                        break
                ad.base_loc.x, ad.base_loc.y = pos[0], pos[1]
                ad.base_loc.z = _gz(pos[0], pos[1], pos[2])
                pose = sample_motion(motion, t_local, ad.params, prof["rig_type"])
                ad.apply_pose(pose, base_yaw_deg=yaw, ground_snap=True)
            else:
                su = smoothstep(u, 0.0, 1.0)
                p0, p1 = acfg["start_pos"], acfg["end_pos"]
                x = lerp(p0[0], p1[0], su)
                y = lerp(p0[1], p1[1], su)
                z = lerp(p0[2], p1[2], su)
                ad.base_loc.x = x
                ad.base_loc.y = y
                ad.base_loc.z = _gz(x, y, z)
                y0 = float(acfg.get("yaw_deg", 0.0))
                y1 = float(acfg.get("yaw_end_deg", y0))
                yaw = lerp(y0, y1, su)
                pose = sample_motion(acfg["motion"], t_local, ad.params, prof["rig_type"])
                ad.apply_pose(pose, base_yaw_deg=yaw, ground_snap=True)

        # Update props deterministically (tween + optional visibility range)
        for obj, pr, p0, p1 in props:
            su = smoothstep(u, 0.0, 1.0)
            px = lerp(p0[0], p1[0], su)
            py = lerp(p0[1], p1[1], su)
            pz = lerp(p0[2], p1[2], su)
            obj.location = (px, py, _gz(px, py, pz) if pr.get("auto_ground", False) else pz)
            sr = pr.get("show_range")
            if sr is not None:
                vis = sr[0] <= u <= sr[1]
                obj.hide_render = not vis
                for ch in obj.children:
                    ch.hide_render = not vis

        # Solve & apply deterministic camera
        if "target_actor" in cam_cfg:
            ad, _, _ = actors[cam_cfg["target_actor"]]
            tgt = (ad.base_loc.x, ad.base_loc.y, ad.base_loc.z + float(cam_cfg.get("target_z", 0.75)))
        else:
            tgt = tuple(cam_cfg["target"])
        cstate = cam_rig.solve(cam_cfg["mode"], cam_cfg["composition"], tgt, u=u, params=cam_cfg.get("params"))
        cam_rig.apply(cstate, t=t_local)

        bpy.context.scene.render.filepath = str(frame_dir / f"f_{fi:04d}.png")
        bpy.ops.render.render(write_still=True)

    render_s = time.perf_counter() - t_start

    # Assemble individual H.264 MP4 strip (no audio)
    if args.mode == "preview":
        out_mp4 = ROOT / "production" / "previews" / f"{shot['shot_id']}_preview.mp4"
    else:
        out_mp4 = ROOT / "production" / "strips" / scene_id / f"{shot['shot_id']}.mp4"
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-framerate", str(fps),
        "-i", str(frame_dir / "f_%04d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
        str(out_mp4),
    ], check=True)

    # Save 4-frame QC strip (start, 33%, 66%, end)
    qc_sheet = ROOT / "production" / "reports" / f"{shot['shot_id']}_qc.png"
    qc_sheet.parent.mkdir(parents=True, exist_ok=True)
    idxs = [0, n_frames // 3, (2 * n_frames) // 3, n_frames - 1]
    ins = []
    for ix in idxs:
        ins += ["-i", str(frame_dir / f"f_{ix:04d}.png")]
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", *ins,
        "-filter_complex", "[0:v]scale=480:270[a];[1:v]scale=480:270[b];[2:v]scale=480:270[c];[3:v]scale=480:270[d];[a][b][c][d]hstack=inputs=4[out]",
        "-map", "[out]", "-frames:v", "1", str(qc_sheet),
    ], check=True)

    print(f"[STRIP OK] {shot['shot_id']} frames={n_frames} dur={dur:.2f}s res={rx}x{ry} render={render_s:.2f}s -> {out_mp4}")


if __name__ == "__main__":
    main()
