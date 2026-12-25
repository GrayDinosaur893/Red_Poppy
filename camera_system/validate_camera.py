"""Phase 5 Validation Showcase: 8 cinematic shots across Plains Village + Characters + Poppy."""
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
from camera_system.timeline import CameraShot, SceneTimeline
from engine.render import configure_render, query_vram_mb
from validation.mc_box_uv import build_from_spec
from world.composer import build_environment
from world.vanilla_mats import make_vanilla_poppy

OUT_DIR = ROOT / "camera_system" / "out"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    configure_render(res=(640, 360), samples=14, fps=24)

    # Reuse approved Phase 4 Plains Village + Phase 3 Vanilla Box-UV rigs (ZERO modifications!)
    build_environment(ROOT / "world" / "configs" / "plains_village.json", quality="preview", t=0.4)

    g_prof = load_profile("iron_golem")
    b_prof = load_profile("baby_villager")
    golem_rig = build_from_spec(ROOT / g_prof["spec"], ROOT / g_prof["texture"], name="cam_golem", loc=(1.2, -1.2, 0.0))
    baby_rig = build_from_spec(ROOT / b_prof["spec"], ROOT / b_prof["texture"], name="cam_baby", loc=(-0.7, -1.6, 0.0))
    g_ad = UniversalRigAdapter(golem_rig, g_prof)
    b_ad = UniversalRigAdapter(baby_rig, b_prof)

    g_ad.apply_pose(sample_motion("offer", 0.5, g_ad.params, "biped"), base_yaw_deg=18.0, ground_snap=True)
    b_ad.apply_pose(sample_motion("head_tilt", 0.5, b_ad.params, "villager"), base_yaw_deg=-25.0, ground_snap=True)
    poppy = make_vanilla_poppy("HeroPoppy", loc=(0.2, -2.0, 0.0), scale=1.05, glow=1.35)

    # Deterministic 8-shot SceneTimeline showcasing all camera modes & compositions
    shots = [
        CameraShot("establishing",     0.0, 2.0, "static",  "establishing",     lambda t: (0.0, 1.5, 2.2),  lighting="morning"),
        CameraShot("dolly_in",         2.0, 4.0, "dolly",   "wide",             lambda t: (0.2, -1.3, 1.3), lighting="morning"),
        CameraShot("orbit_left",       4.0, 6.0, "orbit",   "medium",           lambda t: (0.3, -1.3, 1.25), lighting="golden_hour", params={"az0": -42.0, "az1": 42.0}),
        CameraShot("orbit_right",      6.0, 8.0, "orbit",   "medium",           lambda t: (0.3, -1.3, 1.25), lighting="golden_hour", params={"az0": -42.0, "az1": 42.0}),
        CameraShot("crane_reveal",     8.0, 10.0, "crane",  "wide",             lambda t: (0.2, -0.5, 1.6), lighting="golden_hour"),
        CameraShot("tracking_side",    10.0, 12.0, "tracking", "medium",        lambda t: (0.1, -1.4, 1.1), lighting="dusk", params={"offset": (-3.8, -4.6, 1.1)}),
        CameraShot("close_up_dof",     12.0, 14.0, "static", "close_up",        lambda t: (-0.5, -1.6, 0.88), lighting="night", params={"az_deg": -22.0}),
        CameraShot("ecu_poppy_night",  14.0, 16.0, "static", "extreme_close_up", lambda t: (0.2, -2.0, 0.42), lighting="poppy", params={"az_deg": -18.0}),
    ]
    tl = SceneTimeline(shots)
    rig = CinematicCameraRig()

    sample_times = [
        ("establishing", 1.0),
        ("dolly_in", 3.6),
        ("orbit_left", 4.2),
        ("orbit_right", 7.8),
        ("crane_reveal", 8.8),
        ("tracking_side", 11.0),
        ("close_up_dof", 13.0),
        ("ecu_poppy_night", 15.0),
    ]

    # Determinism check
    s1, _ = tl.evaluate(rig, 5.2)
    s2, _ = tl.evaluate(rig, 5.2)
    det_ok = (s1["loc"] == s2["loc"] and s1["lens"] == s2["lens"])

    records = []
    sheet_paths = []
    t0 = time.perf_counter()
    for tag, st in sample_times:
        state, shot = tl.evaluate(rig, st)
        apply_cinematic_pass(
            preset=shot.lighting or "morning",
            quality="preview",
            t=st,
            poppy_loc=(0.2, -2.0, 0.55),
            is_closeup=state["dof"],
            dof_target=poppy if tag == "ecu_poppy_night" else baby_rig["head"],
            rim_target=(0.3, -1.3, 1.2) if shot.lighting in ("night", "poppy", "dusk") else None,
        )
        rig.apply(state, t=st, dof_focus_obj=poppy if tag == "ecu_poppy_night" else baby_rig["head"])
        p = OUT_DIR / f"shot_{tag}.png"
        bpy.context.scene.render.filepath = str(p)
        tr = time.perf_counter()
        bpy.ops.render.render(write_still=True)
        rt = time.perf_counter() - tr
        records.append({
            "shot": tag,
            "mode": shot.mode,
            "composition": shot.composition,
            "lighting": shot.lighting,
            "lens_mm": round(state["lens"], 1),
            "dof": state["dof"],
            "motion_blur": bool(bpy.context.scene.render.use_motion_blur),
            "render_s": round(rt, 2),
        })
        sheet_paths.append(p)
        print(f"[CAM] {tag} ({shot.mode}/{shot.composition}, {shot.lighting}, dof={state['dof']}) {rt:.2f}s")

    total_s = time.perf_counter() - t0
    vram = query_vram_mb()

    # Stitch 4x2 contact sheet
    sheet = OUT_DIR / "camera_showcase_sheet.png"
    in_args = []
    for p in sheet_paths:
        in_args += ["-i", str(p)]
    layout = "|".join(f"{(i % 2) * 640}_{(i // 2) * 360}" for i in range(8))
    filt = "".join(f"[{i}:v]" for i in range(8)) + f"xstack=inputs=8:layout={layout}[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *in_args, "-filter_complex", filt, "-map", "[out]", "-frames:v", "1", str(sheet)], check=True)

    res = {
        "phase2_independent_status": "PENDING_PHASE2",
        "deterministic_ok": det_ok,
        "motion_blur_disabled": all(not r["motion_blur"] for r in records),
        "total_render_s": round(total_s, 2),
        "vram_post_render": vram,
        "shots": records,
    }
    (OUT_DIR / "camera_results.json").write_text(json.dumps(res, indent=2), encoding="utf8")

    lines = [
        "# Phase 5: Universal Cinematic Scene & Camera Framework Validation Report",
        "",
        "> **Phase 2 Independent Screenshot Validation:** **`PENDING_PHASE2`** (unchanged).",
        "",
        f"- **Deterministic evaluation:** **`{'PASS' if det_ok else 'FAIL'}`**",
        f"- **Motion blur disabled across all shots:** **`{'PASS' if res['motion_blur_disabled'] else 'FAIL'}`**",
        f"- **Total render time (8 shots, `640×360`):** `{total_s:.2f}s` | **Post-render VRAM:** `{vram}`",
        "- **View transform:** `Standard` (preserved Minecraft hue/contrast; ACES/AgX compatible toggle supported in `engine/render.py`)",
        "",
        "| Shot | Mode | Composition | Lighting | Lens (mm) | DoF | Motion Blur | Render (s) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in records:
        lines.append(
            f"| `{r['shot']}` | `{r['mode']}` | `{r['composition']}` | `{r['lighting']}` | "
            f"{r['lens_mm']} | `{r['dof']}` | `{r['motion_blur']}` | {r['render_s']} |"
        )
    lines += [
        "",
        "## Showcase Sheet",
        "- `camera_showcase_sheet.png` — 4×2 grid of all 8 shots (`establishing`, `dolly_in`, `orbit_left`, `orbit_right`, `crane_reveal`, `tracking_side`, `close_up_dof`, `ecu_poppy_night`)",
    ]
    (OUT_DIR / "camera_validation_report.md").write_text("\n".join(lines), encoding="utf8")
    print(f"[CAMERA VALIDATION DONE] -> {sheet}")


if __name__ == "__main__":
    main()
