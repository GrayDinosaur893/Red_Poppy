"""Deterministic camera helpers: wide, close, push_in, follow, low_angle, shake."""
import math
import random
import bpy
from mathutils import Vector
from engine.anim import smoothstep, lerp


def ensure_camera(name="Camera", lens=35.0):
    cam = bpy.data.objects.get(name)
    if cam is None:
        data = bpy.data.cameras.new(name)
        cam = bpy.data.objects.new(name, data)
        bpy.context.collection.objects.link(cam)
    cam.data.lens = lens
    cam.data.clip_start = 0.05
    cam.data.clip_end = 250.0
    bpy.context.scene.camera = cam
    return cam


def look_at(cam, loc, target, roll_deg=0.0):
    cam.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam.rotation_euler = rot_quat.to_euler()
    if roll_deg:
        cam.rotation_euler.rotate_axis("Z", math.radians(roll_deg))


def wide(cam, center, dist=9.0, az_deg=-25.0, el_deg=18.0, lens=28.0):
    a, e = math.radians(az_deg), math.radians(el_deg)
    loc = (
        center[0] + dist * math.sin(a) * math.cos(e),
        center[1] - dist * math.cos(a) * math.cos(e),
        center[2] + dist * math.sin(e),
    )
    cam.data.lens = lens
    look_at(cam, loc, center)


def close(cam, center, dist=3.0, az_deg=-15.0, el_deg=6.0, lens=48.0):
    wide(cam, center, dist=dist, az_deg=az_deg, el_deg=el_deg, lens=lens)


def push_in(cam, t, t0, t1, center, dist0=6.5, dist1=3.2, az_deg=-18.0, el_deg=10.0, lens=38.0):
    u = smoothstep(t, t0, t1)
    wide(cam, center, dist=lerp(dist0, dist1, u), az_deg=az_deg, el_deg=el_deg, lens=lens)


def follow(cam, target_pos, offset=(0.0, -5.5, 2.1), look_offset=(0.0, 0.0, 0.9), lens=32.0):
    loc = (target_pos[0] + offset[0], target_pos[1] + offset[1], target_pos[2] + offset[2])
    tgt = (target_pos[0] + look_offset[0], target_pos[1] + look_offset[1], target_pos[2] + look_offset[2])
    cam.data.lens = lens
    look_at(cam, loc, tgt)


def low_angle(cam, center, dist=4.6, az_deg=-20.0, z_cam=0.45, lens=26.0):
    a = math.radians(az_deg)
    loc = (center[0] + dist * math.sin(a), center[1] - dist * math.cos(a), z_cam)
    cam.data.lens = lens
    look_at(cam, loc, center)


def shake(cam, t, amp=0.06, seed=42, freq=22.0):
    """Deterministic time-seeded handheld micro-shake."""
    bucket = int(t * freq)
    rng = random.Random(seed + bucket * 7919)
    cam.location.x += rng.uniform(-amp, amp)
    cam.location.y += rng.uniform(-amp * 0.5, amp * 0.5)
    cam.location.z += rng.uniform(-amp, amp)
