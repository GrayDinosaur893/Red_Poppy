"""Universal Animation Core — character-independent, deterministic, function of time t.

Reuses easing helpers from engine/anim.py. Zero Blender-specific hardcoding per character.
"""
from dataclasses import dataclass, field
from typing import Callable
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.anim import clamp, lerp, smoothstep, ease_out_back  # noqa: E402

EASING_FN = {
    "linear": lambda u: u,
    "smooth": lambda u: u * u * (3.0 - 2.0 * u),
    "ease_out_back": ease_out_back,
}


def empty_pose() -> dict:
    """Canonical logical pose dict:
    - joint rotations in degrees (rx, ry, rz)
    - root_offset in blocks (dx, dy, dz)
    """
    return {"joints": {}, "root_offset": (0.0, 0.0, 0.0)}


def blend_poses(a: dict, b: dict, weight: float) -> dict:
    """Linearly blend two logical poses (weight=0 -> a, weight=1 -> b)."""
    w = clamp(weight)
    out = empty_pose()
    ra, rb = a.get("root_offset", (0.0, 0.0, 0.0)), b.get("root_offset", (0.0, 0.0, 0.0))
    out["root_offset"] = (lerp(ra[0], rb[0], w), lerp(ra[1], rb[1], w), lerp(ra[2], rb[2], w))

    keys = set(a.get("joints", {}).keys()) | set(b.get("joints", {}).keys())
    for k in keys:
        va = a.get("joints", {}).get(k, (0.0, 0.0, 0.0))
        vb = b.get("joints", {}).get(k, (0.0, 0.0, 0.0))
        out["joints"][k] = (lerp(va[0], vb[0], w), lerp(va[1], vb[1], w), lerp(va[2], vb[2], w))
    return out


@dataclass
class Keyframe:
    t: float
    pose: dict
    easing: str = "smooth"


@dataclass
class AnimationClip:
    name: str
    duration: float
    keyframes: list[Keyframe] = field(default_factory=list)
    loop: bool = True
    speed: float = 1.0
    markers: list[tuple[float, str]] = field(default_factory=list)

    def sample(self, t: float) -> dict:
        if not self.keyframes:
            return empty_pose()
        ts = t * self.speed
        if self.loop and self.duration > 0.0:
            ts = ts % self.duration
        else:
            ts = clamp(ts, 0.0, self.duration)

        kfs = sorted(self.keyframes, key=lambda k: k.t)
        if ts <= kfs[0].t:
            return kfs[0].pose
        if ts >= kfs[-1].t:
            return kfs[-1].pose
        for k0, k1 in zip(kfs, kfs[1:]):
            if k0.t <= ts <= k1.t:
                u = (ts - k0.t) / max(1e-6, k1.t - k0.t)
                fn = EASING_FN.get(k0.easing, EASING_FN["smooth"])
                return blend_poses(k0.pose, k1.pose, fn(u))
        return kfs[-1].pose

    def triggered_markers(self, t_prev: float, t_curr: float) -> list[str]:
        """Return markers crossed between t_prev and t_curr (deterministic)."""
        hits = []
        a, b = t_prev * self.speed, t_curr * self.speed
        if self.loop and self.duration > 0.0:
            a, b = a % self.duration, b % self.duration
        for mt, label in self.markers:
            if a <= b and a <= mt <= b:
                hits.append(label)
        return hits


class AnimationStateMachine:
    """Deterministic state machine with smooth cross-fade transitions & marker callbacks."""

    def __init__(self, states: dict[str, Callable[[float, dict], dict]]):
        self.states = states
        self.events: list[tuple[float, str, str]] = []

    def evaluate(
        self,
        t: float,
        schedule: list[tuple[float, str, float]],
        params: dict,
    ) -> dict:
        """Evaluate scheduled state transitions deterministically at time t.

        schedule: sorted list of (start_t, state_name, blend_in_duration)
        """
        if not schedule:
            return empty_pose()
        cur_idx = 0
        for i, (st, _, _) in enumerate(schedule):
            if t >= st:
                cur_idx = i
            else:
                break
        st_cur, name_cur, blend_dur = schedule[cur_idx]
        pose_cur = self.states[name_cur](t - st_cur, params)

        if cur_idx > 0 and blend_dur > 0.0 and (t - st_cur) < blend_dur:
            st_prev, name_prev, _ = schedule[cur_idx - 1]
            pose_prev = self.states[name_prev](t - st_prev, params)
            w = smoothstep(t, st_cur, st_cur + blend_dur)
            return blend_poses(pose_prev, pose_cur, w)
        return pose_cur
