"""Universal Cinematic Camera Rig — pure deterministic functions of time t.

Reuses engine/camera.py (look_at, shake) and engine/anim.py (lerp, smoothstep).
Supports: static, tracking, follow, orbit, crane, dolly, handheld, reveal.
Compositions: establishing, wide, medium, close_up, extreme_close_up.
"""
import math
import sys
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.anim import lerp, smoothstep  # noqa: E402
from engine.camera import ensure_camera, look_at, shake  # noqa: E402

COMPOSITIONS = {
    "establishing":     {"dist": 19.0, "el_deg": 28.0, "lens": 24.0, "dof": False},
    "wide":             {"dist": 12.5, "el_deg": 18.0, "lens": 28.0, "dof": False},
    "medium":           {"dist": 6.4,  "el_deg": 10.0, "lens": 38.0, "dof": False},
    "close_up":         {"dist": 3.1,  "el_deg": 5.0,  "lens": 52.0, "dof": True},
    "extreme_close_up": {"dist": 1.65, "el_deg": 3.0,  "lens": 68.0, "dof": True},
}


def _spherical_pos(center, dist: float, az_deg: float, el_deg: float) -> tuple[float, float, float]:
    a, e = math.radians(az_deg), math.radians(el_deg)
    return (
        center[0] + dist * math.sin(a) * math.cos(e),
        center[1] - dist * math.cos(a) * math.cos(e),
        center[2] + dist * math.sin(e),
    )


class CinematicCameraRig:
    """Stateless deterministic camera solver producing (loc, target, lens, dof_enabled)."""

    def __init__(self, name: str = "Camera"):
        self.cam = ensure_camera(name=name)

    def solve(
        self,
        mode: str,
        composition: str,
        target: tuple[float, float, float],
        u: float = 0.0,
        params: dict | None = None,
    ) -> dict:
        p = params or {}
        comp = COMPOSITIONS[composition]
        dist = float(p.get("dist", comp["dist"]))
        el = float(p.get("el_deg", comp["el_deg"]))
        az = float(p.get("az_deg", -22.0))
        lens = float(p.get("lens", comp["lens"]))
        dof = bool(p.get("dof", comp["dof"]))
        eyeline_x = float(p.get("eyeline_bias_x", 0.0))

        tgt = (target[0] + eyeline_x, target[1], target[2])

        if mode == "static":
            loc = _spherical_pos(tgt, dist, az, el)
        elif mode == "dolly":
            d0 = float(p.get("dist0", dist * 1.45))
            d1 = float(p.get("dist1", dist * 0.72))
            loc = _spherical_pos(tgt, lerp(d0, d1, smoothstep(u, 0.0, 1.0)), az, el)
        elif mode == "orbit":
            az0 = float(p.get("az0", az - 35.0))
            az1 = float(p.get("az1", az + 35.0))
            loc = _spherical_pos(tgt, dist, lerp(az0, az1, smoothstep(u, 0.0, 1.0)), el)
        elif mode == "crane":
            el0 = float(p.get("el0", el + 26.0))
            el1 = float(p.get("el1", max(6.0, el - 4.0)))
            d0 = float(p.get("dist0", dist * 1.25))
            d1 = float(p.get("dist1", dist * 0.90))
            su = smoothstep(u, 0.0, 1.0)
            loc = _spherical_pos(tgt, lerp(d0, d1, su), az, lerp(el0, el1, su))
        elif mode == "tracking":
            off = p.get("offset", (-3.2, -dist * 0.85, 1.4))
            loc = (tgt[0] + off[0], tgt[1] + off[1], tgt[2] + off[2])
        elif mode == "follow":
            off = p.get("offset", (0.0, -dist, max(1.2, dist * 0.28)))
            loc = (tgt[0] + off[0], tgt[1] + off[1], tgt[2] + off[2])
        elif mode == "reveal":
            su = smoothstep(u, 0.0, 1.0)
            loc = _spherical_pos(tgt, lerp(dist * 0.75, dist * 1.35, su), lerp(az - 20.0, az + 15.0, su), lerp(6.0, el + 12.0, su))
        elif mode == "handheld":
            loc = _spherical_pos(tgt, dist, az, el)
        else:
            raise ValueError(f"Unknown camera mode: '{mode}'")

        return {
            "loc": loc,
            "target": tgt,
            "lens": lens,
            "dof": dof,
            "shake_amp": float(p.get("shake_amp", 0.06 if mode == "handheld" else 0.0)),
        }

    def apply(self, state: dict, t: float = 0.0, dof_focus_obj=None, fstop: float = 2.8):
        self.cam.data.lens = state["lens"]
        look_at(self.cam, state["loc"], state["target"])
        if state.get("shake_amp", 0.0) > 0.0:
            shake(self.cam, t, amp=state["shake_amp"], seed=73, freq=18.0)

        self.cam.data.dof.use_dof = bool(state["dof"])
        if state["dof"]:
            if dof_focus_obj is not None:
                self.cam.data.dof.focus_object = dof_focus_obj
            else:
                self.cam.data.dof.focus_distance = (Vector(state["target"]) - Vector(state["loc"])).length
            self.cam.data.dof.aperture_fstop = fstop
