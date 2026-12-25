"""Reusable Motion Library — 16 universal primitives + quadruped locomotion.

All motions are pure functions of (t, params) returning logical poses in degrees/blocks.
Forward axis is strictly -Y (negative X rotation swings limbs forward toward -Y).
"""
import math
from animation.core import empty_pose, clamp

# Motion metadata: rig types and logical joint requirements
MOTION_SPECS = {
    "idle":           {"rigs": {"biped", "villager", "quadruped", "hopper"}, "needs_any": ["head"]},
    "walk":           {"rigs": {"biped", "villager", "quadruped", "hopper"}, "needs_any": ["left_hip", "front_left_leg"]},
    "run":            {"rigs": {"biped", "villager", "quadruped", "hopper"}, "needs_any": ["left_hip", "front_left_leg"]},
    "jump":           {"rigs": {"biped", "villager", "quadruped", "hopper"}, "needs_any": ["left_hip", "front_left_leg"]},
    "turn":           {"rigs": {"biped", "villager", "quadruped", "hopper"}, "needs_any": ["head"]},
    "look_at_target": {"rigs": {"biped", "villager", "quadruped", "hopper"}, "needs_any": ["head"]},
    "head_tilt":      {"rigs": {"biped", "villager", "quadruped", "hopper"}, "needs_any": ["head"]},
    "reach":          {"rigs": {"biped", "villager"}, "needs_any": ["right_shoulder", "left_shoulder"]},
    "grab":           {"rigs": {"biped", "villager"}, "needs_any": ["right_shoulder", "left_shoulder"]},
    "release":        {"rigs": {"biped", "villager"}, "needs_any": ["right_shoulder", "left_shoulder"]},
    "offer":          {"rigs": {"biped", "villager"}, "needs_any": ["right_shoulder", "left_shoulder"]},
    "wave":           {"rigs": {"biped", "villager"}, "needs_any": ["right_shoulder"]},
    "crouch":         {"rigs": {"biped", "villager", "quadruped"}, "needs_any": ["left_hip", "front_left_leg"]},
    "kneel":          {"rigs": {"biped", "villager"}, "needs_any": ["left_hip", "right_hip"]},
    "sit":            {"rigs": {"biped", "villager", "quadruped"}, "needs_any": ["left_hip", "front_left_leg"]},
    "lie_down":       {"rigs": {"biped", "villager", "quadruped"}, "needs_any": ["head"]},
}


def check_compatibility(motion_name: str, adapter) -> tuple[bool, str]:
    spec = MOTION_SPECS.get(motion_name)
    if not spec:
        return False, f"unknown motion '{motion_name}'"
    if not adapter.supports(motion_name):
        return False, f"not declared in profile supported_motions for '{adapter.profile.get('id')}'"
    rig_type = adapter.profile.get("rig_type", "")
    if rig_type not in spec["rigs"]:
        return False, f"rig_type '{rig_type}' incompatible (needs {sorted(spec['rigs'])})"
    if not any(adapter.has_joint(j) for j in spec["needs_any"]):
        return False, f"missing required joint (needs any of {spec['needs_any']})"
    return True, "ok"


def sample_motion(motion_name: str, t: float, params: dict | None = None, rig_type: str = "biped") -> dict:
    p = params or {}
    fn = MOTION_FUNCS[motion_name]
    return fn(t, p, rig_type)


def _m_idle(t, p, rig_type):
    pose = empty_pose()
    freq = p.get("idle_freq", 0.35)
    s = math.sin(t * freq * math.tau)
    pose["joints"]["head"] = (s * 2.5, 0.0, math.sin(t * freq * 0.6 * math.tau) * 3.0)
    if rig_type == "quadruped":
        pose["joints"]["tail"] = (0.0, 0.0, math.sin(t * 2.2 * math.tau) * 14.0)
    else:
        arm_bias = p.get("arm_idle_x", 0.0)
        pose["joints"]["right_shoulder"] = (arm_bias + s * 2.0, 0.0, 0.0)
        pose["joints"]["left_shoulder"] = (arm_bias - s * 2.0, 0.0, 0.0)
    return pose


def _m_walk(t, p, rig_type):
    pose = empty_pose()
    freq = p.get("walk_freq", 1.1)
    amp = p.get("walk_amp", 28.0)
    s = math.sin(t * freq * math.tau)
    bob = abs(math.cos(t * freq * math.tau)) * p.get("walk_bob", 0.04)
    pose["root_offset"] = (0.0, 0.0, bob)
    if rig_type == "quadruped":
        pose["joints"]["front_left_leg"] = (-s * amp, 0.0, 0.0)
        pose["joints"]["back_right_leg"] = (-s * amp, 0.0, 0.0)
        pose["joints"]["front_right_leg"] = (s * amp, 0.0, 0.0)
        pose["joints"]["back_left_leg"] = (s * amp, 0.0, 0.0)
        pose["joints"]["tail"] = (0.0, 0.0, s * 18.0)
        pose["joints"]["head"] = (math.cos(t * freq * math.tau) * 3.0, 0.0, 0.0)
    else:
        arm_amp = p.get("walk_arm_amp", amp * 0.9)
        arm_bias = p.get("arm_idle_x", 0.0)
        pose["joints"]["right_hip"] = (-s * amp, 0.0, 0.0)
        pose["joints"]["left_hip"] = (s * amp, 0.0, 0.0)
        pose["joints"]["right_shoulder"] = (arm_bias + s * arm_amp, 0.0, 0.0)
        pose["joints"]["left_shoulder"] = (arm_bias - s * arm_amp, 0.0, 0.0)
    return pose


def _m_run(t, p, rig_type):
    rp = dict(p)
    rp["walk_freq"] = p.get("run_freq", 2.0)
    rp["walk_amp"] = p.get("run_amp", 46.0)
    rp["walk_bob"] = p.get("run_bob", 0.08)
    pose = _m_walk(t, rp, rig_type)
    pose["joints"]["head"] = (6.0, 0.0, 0.0)
    return pose


def _m_jump(t, p, rig_type):
    pose = empty_pose()
    u = (t % 1.0)
    arc = 4.0 * u * (1.0 - u)
    pose["root_offset"] = (0.0, 0.0, arc * p.get("jump_height", 0.55))
    if rig_type == "quadruped":
        pose["joints"]["front_left_leg"] = (-arc * 30.0, 0.0, 0.0)
        pose["joints"]["front_right_leg"] = (-arc * 30.0, 0.0, 0.0)
        pose["joints"]["back_left_leg"] = (arc * 28.0, 0.0, 0.0)
        pose["joints"]["back_right_leg"] = (arc * 28.0, 0.0, 0.0)
    else:
        pose["joints"]["right_hip"] = (-arc * 25.0, 0.0, 0.0)
        pose["joints"]["left_hip"] = (arc * 18.0, 0.0, 0.0)
        pose["joints"]["right_shoulder"] = (-arc * 55.0, 0.0, 0.0)
        pose["joints"]["left_shoulder"] = (-arc * 55.0, 0.0, 0.0)
    return pose


def _m_turn(t, p, rig_type):
    pose = empty_pose()
    u = clamp(t / max(0.01, p.get("turn_dur", 0.8)))
    yaw = math.sin(u * math.pi * 0.5) * p.get("turn_head_deg", 28.0)
    pose["joints"]["head"] = (0.0, 0.0, yaw)
    return pose


def _m_look_at(t, p, rig_type):
    pose = empty_pose()
    pose["joints"]["head"] = p.get("look_deg", (8.0, 0.0, -18.0))
    return pose


def _m_head_tilt(t, p, rig_type):
    pose = empty_pose()
    ang = p.get("tilt_deg", 14.0) * math.sin(clamp(t / 0.5) * math.pi * 0.5)
    pose["joints"]["head"] = (4.0, ang, 0.0)
    return pose


def _m_reach(t, p, rig_type):
    pose = empty_pose()
    u = clamp(t / 0.45)
    ang = -p.get("reach_deg", 78.0) * u
    pose["joints"]["right_shoulder"] = (ang, 0.0, 0.0)
    pose["joints"]["head"] = (6.0 * u, 0.0, -6.0 * u)
    return pose


def _m_grab(t, p, rig_type):
    pose = _m_reach(0.45, p, rig_type)
    pose["joints"]["left_shoulder"] = (-p.get("reach_deg", 78.0) * 0.72, 0.0, 0.0)
    pose["joints"]["right_elbow"] = (-20.0, 0.0, 0.0)
    return pose


def _m_release(t, p, rig_type):
    pose = empty_pose()
    u = clamp(t / 0.45)
    ang = -p.get("reach_deg", 72.0) * (1.0 - u)
    pose["joints"]["right_shoulder"] = (ang, 0.0, 0.0)
    pose["joints"]["left_shoulder"] = (ang, 0.0, 0.0)
    return pose


def _m_offer(t, p, rig_type):
    pose = empty_pose()
    ang = -p.get("offer_deg", 72.0)
    pose["joints"]["right_shoulder"] = (ang, 0.0, 0.0)
    pose["joints"]["left_shoulder"] = (ang, 0.0, 0.0)
    pose["joints"]["head"] = (p.get("offer_head_pitch", 10.0), 0.0, 0.0)
    return pose


def _m_wave(t, p, rig_type):
    pose = empty_pose()
    pose["joints"]["right_shoulder"] = (-135.0, 0.0, math.sin(t * 2.5 * math.tau) * 18.0)
    pose["joints"]["head"] = (-4.0, 6.0, 0.0)
    return pose


def _m_crouch(t, p, rig_type):
    pose = empty_pose()
    pose["root_offset"] = (0.0, 0.0, -p.get("crouch_drop", 0.14))
    if rig_type == "quadruped":
        pose["joints"]["front_left_leg"] = (28.0, 0.0, 0.0)
        pose["joints"]["front_right_leg"] = (28.0, 0.0, 0.0)
        pose["joints"]["back_left_leg"] = (-28.0, 0.0, 0.0)
        pose["joints"]["back_right_leg"] = (-28.0, 0.0, 0.0)
    else:
        pose["joints"]["head"] = (12.0, 0.0, 0.0)
        pose["joints"]["right_hip"] = (-24.0, 0.0, 0.0)
        pose["joints"]["left_hip"] = (24.0, 0.0, 0.0)
    return pose


def _m_kneel(t, p, rig_type):
    pose = empty_pose()
    pose["joints"]["right_hip"] = (-38.0, 0.0, 0.0)
    pose["joints"]["left_hip"] = (38.0, 0.0, 0.0)
    pose["joints"]["right_shoulder"] = (-45.0, 0.0, 0.0)
    pose["joints"]["left_shoulder"] = (-45.0, 0.0, 0.0)
    pose["joints"]["head"] = (12.0, 0.0, 0.0)
    return pose


def _m_sit(t, p, rig_type):
    pose = empty_pose()
    if rig_type == "quadruped":
        pose["joints"]["back_left_leg"] = (-68.0, 0.0, 0.0)
        pose["joints"]["back_right_leg"] = (-68.0, 0.0, 0.0)
        pose["joints"]["tail"] = (0.0, 0.0, math.sin(t * 1.4 * math.tau) * 16.0)
        pose["joints"]["head"] = (-8.0, 6.0, 0.0)
    else:
        pose["joints"]["right_hip"] = (-82.0, 0.0, 0.0)
        pose["joints"]["left_hip"] = (-82.0, 0.0, 0.0)
        pose["joints"]["right_shoulder"] = (-20.0, 0.0, 0.0)
        pose["joints"]["left_shoulder"] = (-20.0, 0.0, 0.0)
    return pose


def _m_lie_down(t, p, rig_type):
    pose = empty_pose()
    if rig_type == "quadruped":
        pose["root_offset"] = (0.0, 0.0, -0.18)
        pose["joints"]["front_left_leg"] = (-75.0, 0.0, 0.0)
        pose["joints"]["front_right_leg"] = (-75.0, 0.0, 0.0)
        pose["joints"]["back_left_leg"] = (-75.0, 0.0, 0.0)
        pose["joints"]["back_right_leg"] = (-75.0, 0.0, 0.0)
        pose["joints"]["head"] = (10.0, 14.0, 0.0)
    else:
        pose["joints"]["head"] = (6.0, 0.0, 0.0)
        pose["joints"]["right_shoulder"] = (0.0, 0.0, -10.0)
        pose["joints"]["left_shoulder"] = (0.0, 0.0, 10.0)
    return pose


MOTION_FUNCS = {
    "idle": _m_idle,
    "walk": _m_walk,
    "run": _m_run,
    "jump": _m_jump,
    "turn": _m_turn,
    "look_at_target": _m_look_at,
    "head_tilt": _m_head_tilt,
    "reach": _m_reach,
    "grab": _m_grab,
    "release": _m_release,
    "offer": _m_offer,
    "wave": _m_wave,
    "crouch": _m_crouch,
    "kneel": _m_kneel,
    "sit": _m_sit,
    "lie_down": _m_lie_down,
}
