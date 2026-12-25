"""Cinematic Effects Bridge — integrates engine/shaders.py with optional rim lighting.

Preserves crisp 16x16 Closest textures and guarantees NO unwanted motion blur.
Uses 'Standard' view transform by default to preserve Minecraft palette fidelity.
"""
import math
import bpy
from engine.shaders import apply_shader_pack


def add_fresnel_rim_light(name: str, target_loc, color=(0.55, 0.78, 1.0), energy: float = 42.0, offset=(2.5, 3.2, 2.8)):
    """Add a soft back-rim AREA light for silhouette separation (no material edits!)."""
    old = bpy.data.objects.get(name)
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)
    data = bpy.data.lights.new(name, type="AREA")
    data.energy = energy
    data.color = color
    data.size = 2.6
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    loc = (target_loc[0] + offset[0], target_loc[1] + offset[1], target_loc[2] + offset[2])
    obj.location = loc
    from mathutils import Vector
    direction = Vector(target_loc) - Vector(loc)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj


def apply_cinematic_pass(
    preset: str,
    quality: str = "preview",
    t: float = 0.0,
    poppy_loc=None,
    is_closeup: bool = False,
    dof_target=None,
    rim_target=None,
):
    apply_shader_pack(
        preset=preset,
        quality=quality,
        t=t,
        poppy_loc=poppy_loc,
        is_closeup=is_closeup,
        dof_target=dof_target,
    )
    # Guarantee NO motion blur for crisp pixel-art motion
    bpy.context.scene.render.use_motion_blur = False
    if rim_target is not None:
        rim_col = (0.45, 0.74, 1.0) if preset in ("night", "poppy") else (1.0, 0.88, 0.68)
        add_fresnel_rim_light("RP_CinRim", rim_target, color=rim_col, energy=36.0 if preset in ("night", "poppy") else 24.0)
