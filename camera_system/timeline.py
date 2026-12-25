"""Universal Scene & Camera Timeline — deterministic keyframes, cuts, blends & markers."""
from dataclasses import dataclass, field
from typing import Callable
from camera_system.rig import CinematicCameraRig
from engine.anim import clamp, lerp, smoothstep


@dataclass
class CameraShot:
    name: str
    t0: float
    t1: float
    mode: str
    composition: str
    target_fn: Callable[[float], tuple[float, float, float]]
    transition: str = "cut"  # "cut" | "blend"
    blend_dur: float = 0.35
    params: dict = field(default_factory=dict)
    lighting: str | None = None
    markers: list[tuple[float, str]] = field(default_factory=list)


def _blend_states(a: dict, b: dict, w: float) -> dict:
    return {
        "loc": tuple(lerp(a["loc"][i], b["loc"][i], w) for i in range(3)),
        "target": tuple(lerp(a["target"][i], b["target"][i], w) for i in range(3)),
        "lens": lerp(a["lens"], b["lens"], w),
        "dof": b["dof"] if w >= 0.5 else a["dof"],
        "shake_amp": lerp(a.get("shake_amp", 0.0), b.get("shake_amp", 0.0), w),
    }


class SceneTimeline:
    """Deterministic multi-shot camera timeline."""

    def __init__(self, shots: list[CameraShot]):
        self.shots = sorted(shots, key=lambda s: s.t0)

    def duration(self) -> float:
        return self.shots[-1].t1 if self.shots else 0.0

    def active_shot_index(self, t: float) -> int:
        for i, s in enumerate(self.shots):
            if s.t0 <= t <= s.t1:
                return i
        return max(0, len(self.shots) - 1) if t >= self.duration() else 0

    def evaluate(self, rig: CinematicCameraRig, t: float) -> tuple[dict, CameraShot]:
        idx = self.active_shot_index(t)
        shot = self.shots[idx]
        u = clamp((t - shot.t0) / max(1e-5, shot.t1 - shot.t0))
        st_cur = rig.solve(shot.mode, shot.composition, shot.target_fn(t), u=u, params=shot.params)

        if idx > 0 and shot.transition == "blend" and shot.blend_dur > 0.0:
            dt = t - shot.t0
            if 0.0 <= dt < shot.blend_dur:
                prev = self.shots[idx - 1]
                pu = clamp((t - prev.t0) / max(1e-5, prev.t1 - prev.t0))
                st_prev = rig.solve(prev.mode, prev.composition, prev.target_fn(t), u=pu, params=prev.params)
                w = smoothstep(dt, 0.0, shot.blend_dur)
                return _blend_states(st_prev, st_cur, w), shot
        return st_cur, shot
