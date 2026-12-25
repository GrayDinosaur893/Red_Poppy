"""Lighting presets for 'THE LITTLE RED POPPY' (Standard view transform)."""
import math
import bpy


def _clear_lights():
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)


def _setup_world(color, strength=1.0, fog_density=0.0, fog_color=None):
    scene = bpy.context.scene
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0.0

    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (*color, 1.0)
    bg.inputs["Strength"].default_value = strength
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if fog_density > 0.0:
        vol = nt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (*(fog_color or color), 1.0)
        vol.inputs["Density"].default_value = fog_density
        vol.inputs["Anisotropy"].default_value = 0.65
        nt.links.new(vol.outputs["Volume"], out.inputs["Volume"])


def _add_sun(name, energy, color, rot_deg, angle_deg=3.0):
    data = bpy.data.lights.new(name, type="SUN")
    data.energy = energy
    data.color = color
    data.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return obj


def _add_area(name, energy, color, loc, rot_deg, size=3.0):
    data = bpy.data.lights.new(name, type="AREA")
    data.energy = energy
    data.color = color
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return obj


def _add_point(name, energy, color, loc, radius=0.18):
    data = bpy.data.lights.new(name, type="POINT")
    data.energy = energy
    data.color = color
    data.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    return obj


def apply_preset(name: str, poppy_loc=(0.0, 0.0, 1.0)):
    _clear_lights()
    if name == "morning":
        _setup_world((0.58, 0.78, 0.96), strength=0.95)
        _add_sun("Sun_Morning", 3.2, (1.0, 0.92, 0.78), (52, 14, -38), 2.5)
        _add_area("Fill_Sky", 45.0, (0.72, 0.85, 1.0), (-4.0, -5.0, 5.0), (55, 0, -35), 4.0)
    elif name == "forest":
        _setup_world((0.28, 0.48, 0.40), strength=0.7, fog_density=0.025, fog_color=(0.75, 0.92, 0.72))
        _add_sun("Sun_Forest", 4.5, (1.0, 0.94, 0.74), (48, 8, -45), 1.5)
        _add_area("Fill_Bounce", 30.0, (0.45, 0.68, 0.45), (0.0, -4.0, 1.5), (100, 0, 0), 5.0)
    elif name == "dusk":
        _setup_world((0.56, 0.34, 0.28), strength=0.65, fog_density=0.015, fog_color=(0.82, 0.48, 0.32))
        _add_sun("Sun_Dusk", 2.4, (1.0, 0.52, 0.28), (74, 0, -58), 4.0)
        _add_area("Rim_Cool", 35.0, (0.38, 0.48, 0.82), (4.0, 4.0, 3.0), (115, 0, 140), 4.0)
    elif name == "night":
        _setup_world((0.06, 0.10, 0.22), strength=0.65, fog_density=0.014, fog_color=(0.12, 0.18, 0.36))
        _add_sun("Moon_Key", 1.15, (0.62, 0.74, 1.0), (55, 10, -145), 4.0)
        _add_area("Night_Rim", 32.0, (0.42, 0.58, 0.95), (3.5, 4.0, 3.5), (120, 0, 145), 4.5)
    elif name == "poppy":
        _setup_world((0.05, 0.09, 0.20), strength=0.60, fog_density=0.012, fog_color=(0.12, 0.18, 0.36))
        _add_sun("Moon_Key", 1.05, (0.62, 0.74, 1.0), (52, 12, -140), 4.0)
        _add_area("Rim_Back", 28.0, (0.45, 0.62, 0.98), (3.0, 4.0, 3.2), (122, 0, 142), 4.0)
        _add_point("Poppy_Warm", 28.0, (1.0, 0.36, 0.24), poppy_loc, radius=0.22)
    else:
        raise ValueError(f"Unknown lighting preset: {name}")
