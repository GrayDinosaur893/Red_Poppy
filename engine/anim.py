"""Deterministic time-based animation helpers. No hidden state."""
import math


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, x))


def lerp(a: float, b: float, u: float) -> float:
    return a + (b - a) * u


def smoothstep(t: float, t0: float, t1: float) -> float:
    if t1 <= t0:
        return 1.0 if t >= t1 else 0.0
    u = clamp((t - t0) / (t1 - t0))
    return u * u * (3.0 - 2.0 * u)


def ease_out_back(u: float, overshoot: float = 1.35) -> float:
    u = clamp(u)
    p = u - 1.0
    return 1.0 + (overshoot + 1.0) * p * p * p + overshoot * p * p


def anticipation_curve(t: float, t0: float, dur: float, windup: float = 0.22) -> float:
    """Returns 0 before t0, slight negative windup, then settles smoothly at 1."""
    if t <= t0:
        return 0.0
    u = clamp((t - t0) / max(1e-4, dur))
    if u < windup:
        w = u / windup
        return -0.18 * math.sin(w * math.pi)
    v = (u - windup) / (1.0 - windup)
    return v * v * (3.0 - 2.0 * v)


def walk_cycle(t: float, freq: float = 2.4, amp: float = 0.55) -> tuple[float, float, float]:
    """Return (left_swing, right_swing, bob_z) from time t only."""
    phase = t * freq * math.tau
    s = math.sin(phase)
    return (s * amp, -s * amp, abs(math.cos(phase)) * 0.06)


def idle_breath(t: float, phase: float = 0.0, amp: float = 0.025) -> float:
    return math.sin(t * 2.1 + phase) * amp


def squash_scale(amount: float) -> tuple[float, float, float]:
    """Volume-preserving vertical squash/stretch."""
    sz = max(0.65, min(1.45, 1.0 + amount))
    xy = 1.0 / math.sqrt(sz)
    return (xy, xy, sz)
