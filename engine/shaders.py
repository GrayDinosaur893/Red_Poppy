"""Cinematic voxel 'shader pack' for 'THE LITTLE RED POPPY' (Blender 5.x EEVEE).

Quality levels: off | preview | final
Presets: morning | golden_hour | forest | dusk | night | poppy
All animated effects (water ripples, wind sway, clouds) are pure functions of time t.
Keeps 16x16 block textures sharp (Closest interpolation) and never uses motion blur.
"""
import math
import bpy

# Preset table: sky gradient, sun, fog/volumetrics, glare, color balance
PRESETS = {
    "morning": {
        # Matched to local BSL_v10.1.1.zip defaults (LIGHT_M / AMBIENT_M)
        "sky_horizon": (1.00, 0.82, 0.62),
        "sky_zenith": (0.42, 0.68, 0.98),
        "cloud_color": (1.00, 0.95, 0.88),
        "cloud_strength": 0.44,
        "stars": 0.0,
        "sun_energy": 3.6,
        "sun_color": (1.00, 0.63, 0.31),
        "sun_rot_deg": (58.0, 12.0, -40.0),
        "sun_angle_deg": 2.4,
        "fill_energy": 44.0,
        "fill_color": (1.00, 0.80, 0.56),
        "volumetrics": False,
        "fog_density": 0.0,
        "fog_color": (1.00, 0.82, 0.62),
        "glare_threshold": 1.00,
        "glare_strength": 0.42,
        "glare_size": 0.68,
        "cb_lift": (1.00, 1.00, 1.01),
        "cb_gamma": (1.02, 1.00, 0.98),
        "cb_gain": (1.04, 1.01, 0.97),
        "exposure": 0.0,
    },
    "golden_hour": {
        # Matched to local BSL_v10.1.1.zip evening/morning warm sun + cool fill
        "sky_horizon": (1.00, 0.68, 0.40),
        "sky_zenith": (0.34, 0.44, 0.78),
        "cloud_color": (1.00, 0.80, 0.58),
        "cloud_strength": 0.48,
        "stars": 0.05,
        "sun_energy": 4.2,
        "sun_color": (1.00, 0.63, 0.31),
        "sun_rot_deg": (72.0, 8.0, -52.0),
        "sun_angle_deg": 2.2,
        "fill_energy": 36.0,
        "fill_color": (0.47, 0.67, 1.00),
        "volumetrics": True,
        "fog_density": 0.013,
        "fog_color": (1.00, 0.78, 0.52),
        "glare_threshold": 0.88,
        "glare_strength": 0.52,
        "glare_size": 0.72,
        "cb_lift": (0.99, 0.98, 1.02),
        "cb_gamma": (1.03, 1.00, 0.96),
        "cb_gain": (1.06, 1.01, 0.92),
        "exposure": 0.05,
    },
    "forest": {
        "sky_horizon": (0.62, 0.84, 0.68),
        "sky_zenith": (0.20, 0.48, 0.46),
        "cloud_color": (0.92, 0.96, 0.90),
        "cloud_strength": 0.32,
        "stars": 0.0,
        "sun_energy": 4.6,
        "sun_color": (1.00, 0.94, 0.72),
        "sun_rot_deg": (48.0, 8.0, -45.0),
        "sun_angle_deg": 1.6,
        "fill_energy": 32.0,
        "fill_color": (0.48, 0.72, 0.48),
        "volumetrics": True,
        "fog_density": 0.020,
        "fog_color": (0.76, 0.92, 0.72),
        "glare_threshold": 0.95,
        "glare_strength": 0.45,
        "glare_size": 0.68,
        "cb_lift": (0.97, 1.01, 0.98),
        "cb_gamma": (1.00, 1.03, 0.98),
        "cb_gain": (1.02, 1.04, 0.96),
        "exposure": 0.0,
    },
    "dusk": {
        "sky_horizon": (0.86, 0.44, 0.30),
        "sky_zenith": (0.14, 0.18, 0.38),
        "cloud_color": (0.94, 0.56, 0.44),
        "cloud_strength": 0.40,
        "stars": 0.35,
        "sun_energy": 2.4,
        "sun_color": (1.00, 0.50, 0.28),
        "sun_rot_deg": (78.0, 0.0, -58.0),
        "sun_angle_deg": 3.5,
        "fill_energy": 32.0,
        "fill_color": (0.38, 0.48, 0.84),
        "volumetrics": False,
        "fog_density": 0.0,
        "fog_color": (0.64, 0.42, 0.40),
        "glare_threshold": 0.90,
        "glare_strength": 0.45,
        "glare_size": 0.65,
        "cb_lift": (0.98, 0.96, 1.03),
        "cb_gamma": (1.03, 0.98, 1.00),
        "cb_gain": (1.06, 0.96, 0.94),
        "exposure": 0.0,
    },
    "night": {
        # Matched to local BSL_v10.1.1.zip LIGHT_N / AMBIENT_N (96, 192, 255)
        "sky_horizon": (0.14, 0.24, 0.40),
        "sky_zenith": (0.02, 0.05, 0.12),
        "cloud_color": (0.28, 0.44, 0.62),
        "cloud_strength": 0.25,
        "stars": 1.0,
        "sun_energy": 1.30,
        "sun_color": (0.38, 0.75, 1.00),
        "sun_rot_deg": (54.0, 10.0, -142.0),
        "sun_angle_deg": 3.8,
        "fill_energy": 30.0,
        "fill_color": (0.38, 0.75, 1.00),
        "volumetrics": False,
        "fog_density": 0.0,
        "fog_color": (0.14, 0.24, 0.40),
        "glare_threshold": 0.75,
        "glare_strength": 0.50,
        "glare_size": 0.70,
        "cb_lift": (0.96, 0.99, 1.05),
        "cb_gamma": (0.97, 1.00, 1.03),
        "cb_gain": (0.94, 1.00, 1.05),
        "exposure": 0.1,
    },
    "poppy": {
        # BSL cyan-blue moonlight + warm BLOCKLIGHT poppy accent (255, 212, 160 / crimson)
        "sky_horizon": (0.12, 0.22, 0.38),
        "sky_zenith": (0.02, 0.04, 0.11),
        "cloud_color": (0.26, 0.40, 0.58),
        "cloud_strength": 0.24,
        "stars": 1.0,
        "sun_energy": 1.20,
        "sun_color": (0.38, 0.75, 1.00),
        "sun_rot_deg": (52.0, 12.0, -140.0),
        "sun_angle_deg": 3.8,
        "fill_energy": 26.0,
        "fill_color": (0.38, 0.75, 1.00),
        "volumetrics": False,
        "fog_density": 0.0,
        "fog_color": (0.12, 0.22, 0.38),
        "glare_threshold": 0.65,
        "glare_strength": 0.60,
        "glare_size": 0.74,
        "cb_lift": (0.96, 0.99, 1.05),
        "cb_gamma": (0.98, 1.00, 1.02),
        "cb_gain": (1.02, 0.99, 1.04),
        "exposure": 0.12,
    },
}

QUALITY_CFG = {
    "off": {"samples": 12, "ao": False, "vol": False, "vol_samples": 0, "vol_tile": "16", "glare": False, "grade": False, "sky_fx": False, "haze": False},
    "preview": {"samples": 16, "ao": True, "vol": True, "vol_samples": 24, "vol_tile": "8", "glare": True, "grade": True, "sky_fx": True, "haze": True},
    "final": {"samples": 32, "ao": True, "vol": True, "vol_samples": 48, "vol_tile": "4", "glare": True, "grade": True, "sky_fx": True, "haze": True},
}


def _clear_lights():
    for obj in list(bpy.data.objects):
        if obj.type == "LIGHT":
            bpy.data.objects.remove(obj, do_unlink=True)


def _add_sun(name, energy, color, rot_deg, angle_deg):
    data = bpy.data.lights.new(name, type="SUN")
    data.energy = energy
    data.color = color
    data.angle = math.radians(angle_deg)
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return obj


def _add_area(name, energy, color, loc, rot_deg, size=4.0):
    data = bpy.data.lights.new(name, type="AREA")
    data.energy = energy
    data.color = color
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return obj


def _add_point(name, energy, color, loc, radius=0.22):
    data = bpy.data.lights.new(name, type="POINT")
    data.energy = energy
    data.color = color
    data.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    return obj


def _build_sky_world(p: dict, q: dict, t: float):
    """Gradient sky + blocky drifting clouds (function of t) + procedural stars + optional god-ray volume."""
    scene = bpy.context.scene
    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0 if q["sky_fx"] else 0.90

    if not q["sky_fx"]:
        bg.inputs["Color"].default_value = (*p["sky_horizon"], 1.0)
        nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
        return

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tex_coord.outputs["Generated"], sep.inputs["Vector"])

    # Sky vertical gradient
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*p["sky_horizon"], 1.0)
    ramp.color_ramp.elements[1].position = 0.45
    ramp.color_ramp.elements[1].color = (*p["sky_zenith"], 1.0)
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])

    sky_color_out = ramp.outputs["Color"]

    # Blocky drifting clouds (Voronoi stepped in XY, driven by time t)
    cloud_map = nt.nodes.new("ShaderNodeMapping")
    cloud_map.inputs["Location"].default_value = (t * 0.035, 0.0, 0.0)
    cloud_map.inputs["Scale"].default_value = (3.8, 3.8, 1.0)
    nt.links.new(tex_coord.outputs["Generated"], cloud_map.inputs["Vector"])

    cloud_vor = nt.nodes.new("ShaderNodeTexVoronoi")
    cloud_vor.feature = "F1"
    cloud_vor.distance = "CHEBYCHEV"
    cloud_vor.inputs["Scale"].default_value = 2.6
    cloud_vor.inputs["Randomness"].default_value = 0.35
    nt.links.new(cloud_map.outputs["Vector"], cloud_vor.inputs["Vector"])

    cloud_thresh = nt.nodes.new("ShaderNodeValToRGB")
    cloud_thresh.color_ramp.interpolation = "CONSTANT"
    cloud_thresh.color_ramp.elements[0].position = 0.0
    cloud_thresh.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
    cloud_thresh.color_ramp.elements[1].position = 0.42
    cloud_thresh.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
    nt.links.new(cloud_vor.outputs["Distance"], cloud_thresh.inputs["Fac"])

    # Only draw clouds above horizon
    z_mask = nt.nodes.new("ShaderNodeMapRange")
    z_mask.inputs["From Min"].default_value = 0.05
    z_mask.inputs["From Max"].default_value = 0.22
    z_mask.clamp = True
    nt.links.new(sep.outputs["Z"], z_mask.inputs["Value"])

    cloud_fac = nt.nodes.new("ShaderNodeMath")
    cloud_fac.operation = "MULTIPLY"
    nt.links.new(cloud_thresh.outputs["Color"], cloud_fac.inputs[0])
    nt.links.new(z_mask.outputs["Result"], cloud_fac.inputs[1])

    cloud_scale = nt.nodes.new("ShaderNodeMath")
    cloud_scale.operation = "MULTIPLY"
    cloud_scale.inputs[1].default_value = p["cloud_strength"]
    nt.links.new(cloud_fac.outputs["Value"], cloud_scale.inputs[0])

    mix_cloud = nt.nodes.new("ShaderNodeMix")
    mix_cloud.data_type = "RGBA"
    mix_cloud.inputs[7].default_value = (*p["cloud_color"], 1.0)
    nt.links.new(cloud_scale.outputs["Value"], mix_cloud.inputs["Factor"])
    nt.links.new(sky_color_out, mix_cloud.inputs[6])
    sky_color_out = mix_cloud.outputs[2]

    # Procedural stars (night / dusk / poppy)
    if p["stars"] > 0.0:
        star_vor = nt.nodes.new("ShaderNodeTexVoronoi")
        star_vor.inputs["Scale"].default_value = 140.0
        nt.links.new(tex_coord.outputs["Generated"], star_vor.inputs["Vector"])

        star_ramp = nt.nodes.new("ShaderNodeValToRGB")
        star_ramp.color_ramp.interpolation = "CONSTANT"
        star_ramp.color_ramp.elements[0].position = 0.0
        star_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
        star_ramp.color_ramp.elements[1].position = 0.08
        star_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(star_vor.outputs["Distance"], star_ramp.inputs["Fac"])

        star_mul = nt.nodes.new("ShaderNodeMath")
        star_mul.operation = "MULTIPLY"
        star_mul.inputs[1].default_value = p["stars"] * 1.4
        nt.links.new(star_ramp.outputs["Color"], star_mul.inputs[0])

        mix_star = nt.nodes.new("ShaderNodeMix")
        mix_star.data_type = "RGBA"
        mix_star.inputs[7].default_value = (1.0, 0.98, 0.92, 1.0)
        nt.links.new(star_mul.outputs["Value"], mix_star.inputs["Factor"])
        nt.links.new(sky_color_out, mix_star.inputs[6])
        sky_color_out = mix_star.outputs[2]

    nt.links.new(sky_color_out, bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Remove any old bounded haze box before rebuilding
    old_haze = bpy.data.objects.get("RP_HazeBox")
    if old_haze is not None:
        bpy.data.objects.remove(old_haze, do_unlink=True)

    # Volumetric god rays ONLY in forest and golden_hour, using a BOUNDED volume box
    # (infinite world VolumeScatter absorbs SUN light from infinity in EEVEE 5.x!)
    if q["vol"] and p["volumetrics"] and p["fog_density"] > 0.0:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.0, 6.0))
        hbox = bpy.context.active_object
        hbox.name = "RP_HazeBox"
        hbox.scale = (34.0, 34.0, 18.0)
        hbox.hide_select = True
        hbox.display_type = "WIRE"

        hmat = bpy.data.materials.get("mat_rp_haze") or bpy.data.materials.new("mat_rp_haze")
        hmat.use_nodes = True
        hnt = hmat.node_tree
        hnt.nodes.clear()
        hout = hnt.nodes.new("ShaderNodeOutputMaterial")
        vol = hnt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Color"].default_value = (*p["fog_color"], 1.0)
        vol.inputs["Density"].default_value = p["fog_density"] * 0.45
        vol.inputs["Anisotropy"].default_value = 0.68
        hnt.links.new(vol.outputs["Volume"], hout.inputs["Volume"])
        hbox.data.materials.append(hmat)


def _apply_material_ao(strength: float = 0.38):
    """Multiply crisp node-based AO into voxel materials without blurring 16x16 pixels."""
    for mat in bpy.data.materials:
        if not mat.use_nodes or mat.name.startswith("mat_water"):
            continue
        nt = mat.node_tree
        if nt.nodes.get("RP_AO") is not None:
            continue
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        base_in = bsdf.inputs["Base Color"]
        if not base_in.is_linked:
            continue
        orig_socket = base_in.links[0].from_socket
        nt.links.remove(base_in.links[0])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.name = "RP_AO"
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.65

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = strength
        nt.links.new(orig_socket, mix_ao.inputs[6])
        nt.links.new(ao.outputs["Color"], mix_ao.inputs[7])
        nt.links.new(mix_ao.outputs[2], base_in)


def make_water_material(t: float = 0.0, quality: str = "preview"):
    """Transparent voxel water with animated normal ripples (function of t) and sky reflection."""
    name = "mat_water_rp"
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        mat.surface_render_method = "BLENDED" if hasattr(mat, "surface_render_method") else "DITHERED"
        nt = mat.node_tree
        nt.nodes.clear()

        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.14, 0.44, 0.72, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.08
        bsdf.inputs["Alpha"].default_value = 0.76
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.333
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.75
            bsdf.inputs["Coat Roughness"].default_value = 0.05

        if quality != "off":
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.name = "WaterMap"
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = 6.5
            noise.inputs["Detail"].default_value = 3.0
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.22
            bump.inputs["Distance"].default_value = 0.06
            nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
            nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
            nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Animate ripple offset deterministically from t
    mp = mat.node_tree.nodes.get("WaterMap")
    if mp is not None:
        mp.inputs["Location"].default_value = (t * 0.45, t * 0.22, t * 0.10)
    return mat


def apply_wind_sway(objects, t: float, amp_deg: float = 4.2, freq: float = 1.15):
    """Gentle deterministic wind sway for foliage, grass tufts, and poppies."""
    for idx, obj in enumerate(objects):
        phase = idx * 1.37
        sway_x = math.sin(t * freq * math.tau + phase) * amp_deg
        sway_y = math.cos(t * freq * 0.7 * math.tau + phase * 0.6) * (amp_deg * 0.55)
        obj.rotation_euler.x = math.radians(sway_x)
        obj.rotation_euler.y = math.radians(sway_y)


def _setup_compositor(p: dict, q: dict):
    """Blender 5.x compositor node group: Glare (Bloom/Fog Glow) + Color Balance grading."""
    scene = bpy.context.scene
    if not (q["glare"] or q["grade"]):
        scene.compositing_node_group = None
        return

    nt = bpy.data.node_groups.get("RP_Comp")
    if nt is None:
        nt = bpy.data.node_groups.new("RP_Comp", "CompositorNodeTree")
    nt.nodes.clear()
    nt.interface.clear()
    nt.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")

    rl = nt.nodes.new("CompositorNodeRLayers")
    out = nt.nodes.new("NodeGroupOutput")
    cur_out = rl.outputs["Image"]

    if q["glare"]:
        glare = nt.nodes.new("CompositorNodeGlare")
        for gtype in ("Fog Glow", "Bloom", "FOG_GLOW"):
            try:
                glare.inputs["Type"].default_value = gtype
                break
            except Exception:
                continue
        glare.inputs["Quality"].default_value = "High" if q["samples"] >= 32 else "Medium"
        glare.inputs["Threshold"].default_value = p["glare_threshold"]
        glare.inputs["Strength"].default_value = p["glare_strength"]
        glare.inputs["Size"].default_value = p["glare_size"]
        nt.links.new(cur_out, glare.inputs["Image"])
        cur_out = glare.outputs["Image"]

    if q["grade"]:
        cb = nt.nodes.new("CompositorNodeColorBalance")
        try:
            cb.inputs["Type"].default_value = "Lift/Gamma/Gain"
        except Exception:
            pass
        cb.inputs["Factor"].default_value = 0.55
        for sock_name, val in (("Lift", p["cb_lift"]), ("Gamma", p["cb_gamma"]), ("Gain", p["cb_gain"])):
            for inp in cb.inputs:
                if inp.name == sock_name and inp.type == "RGBA":
                    inp.default_value = (*val, 1.0)
                    break
        nt.links.new(cur_out, cb.inputs["Image"])
        cur_out = cb.outputs["Image"]

    nt.links.new(cur_out, out.inputs["Image"])
    scene.compositing_node_group = nt


def apply_shader_pack(
    preset: str = "golden_hour",
    quality: str = "preview",
    t: float = 0.0,
    poppy_loc=None,
    is_closeup: bool = False,
    dof_target=None,
):
    """Apply lighting, sky, AO, volumetrics, glare, color grading, and optional close-up DoF."""
    if preset not in PRESETS:
        raise ValueError(f"Unknown preset '{preset}'. Choose from {list(PRESETS)}")
    if quality not in QUALITY_CFG:
        raise ValueError(f"Unknown quality '{quality}'. Choose from {list(QUALITY_CFG)}")

    p = PRESETS[preset]
    q = QUALITY_CFG[quality]
    scene = bpy.context.scene

    # Color management + NO motion blur
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = p["exposure"] if q["grade"] else 0.0
    scene.render.use_motion_blur = False

    # EEVEE quality settings (6GB VRAM friendly)
    eevee = scene.eevee
    if hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = q["samples"]
    if hasattr(eevee, "volumetric_samples"):
        eevee.volumetric_samples = q["vol_samples"] if (q["vol"] and p["volumetrics"]) else 8
    if hasattr(eevee, "volumetric_tile_size"):
        eevee.volumetric_tile_size = q["vol_tile"]
    if hasattr(eevee, "volumetric_end"):
        eevee.volumetric_end = 45.0
    if hasattr(eevee, "use_volumetric_shadows"):
        eevee.use_volumetric_shadows = (quality == "final" and p["volumetrics"])

    _clear_lights()
    _add_sun("Sun_Key", p["sun_energy"], p["sun_color"], p["sun_rot_deg"], p["sun_angle_deg"])
    _add_area("Fill_Sky", p["fill_energy"], p["fill_color"], (-4.0, -5.0, 5.2), (58, 0, -35), size=4.5)
    if poppy_loc is not None and preset in ("poppy", "night", "dusk", "golden_hour"):
        _add_point("Poppy_Glow_Light", 24.0 if preset == "poppy" else 10.0, (1.0, 0.36, 0.22), poppy_loc, radius=0.22)

    _build_sky_world(p, q, t)

    if q["ao"]:
        _apply_material_ao(strength=0.40)

    # Distance haze for mountains (Mist pass optional; subtle volume distance clamped to 45m)
    _setup_compositor(p, q)

    # Depth of field ONLY on close-ups
    cam = scene.camera
    if cam and cam.data:
        cam.data.dof.use_dof = bool(is_closeup and quality != "off")
        if cam.data.dof.use_dof:
            if dof_target is not None:
                cam.data.dof.focus_object = dof_target
            cam.data.dof.aperture_fstop = 2.8
