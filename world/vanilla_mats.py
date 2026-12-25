"""Official local vanilla Minecraft 26.1.1 block material loader for world environments.

Applies authentic biome tinting to greyscale vanilla textures (grass_block_top, oak_leaves).
Original game files remain untouched (reads from red-poppy/reference/vanilla_26.1.1/).
"""
from pathlib import Path
import bpy

V_BLOCK_DIR = (
    Path(__file__).resolve().parent.parent
    / "reference"
    / "vanilla_26.1.1"
    / "assets"
    / "minecraft"
    / "textures"
    / "block"
)

# Authentic vanilla texture mapping + optional biome tint RGB (linear-ish sRGB factor)
VANILLA_MAP = {
    "grass_top":     ("grass_block_top.png", (0.38, 0.72, 0.16)),
    "grass_side":    ("grass_block_side.png", None),
    "dirt":          ("dirt.png", None),
    "path":          ("dirt_path_top.png", None),
    "cobble":        ("cobblestone.png", None),
    "oak_planks":    ("oak_planks.png", None),
    "oak_log":       ("oak_log.png", None),
    "oak_log_top":   ("oak_log_top.png", None),
    "spruce_planks": ("spruce_planks.png", None),
    "spruce_log":    ("spruce_log.png", None),
    "oak_door_top":  ("oak_door_top.png", None),
    "oak_door_bot":  ("oak_door_bottom.png", None),
    "spruce_door_top": ("spruce_door_top.png", None),
    "spruce_door_bot": ("spruce_door_bottom.png", None),
    "glass":         ("glass.png", None),
    "lantern":       ("lantern.png", None),
    "craft_front":   ("crafting_table_front.png", None),
    "craft_top":     ("crafting_table_top.png", None),
    "furnace_on":    ("furnace_front_on.png", None),
    "leaves":        ("oak_leaves.png", (0.28, 0.62, 0.12)),
    "snow":          ("snow.png", None),
    "poppy":         ("poppy.png", None),
    "window":        ("torch.png", (1.0, 0.83, 0.63)),
}


def _load_v_img(filename: str):
    img = bpy.data.images.get(f"v26_{filename}")
    if img is None:
        path = V_BLOCK_DIR / filename
        if not path.exists():
            raise FileNotFoundError(f"Missing vanilla block texture: {path}")
        img = bpy.data.images.load(str(path))
        img.name = f"v26_{filename}"
    return img


def vanilla_block_mat(key: str, mat_name: str | None = None, roughness: float = 0.90, emission: float = 0.0, alpha_cutout: bool = False):
    """Create a Closest-filtered material directly from extracted vanilla 26.1.1 block PNGs."""
    mname = mat_name or f"vmat_{key}"
    mat = bpy.data.materials.get(mname)
    if mat is not None:
        return mat

    fname, tint = VANILLA_MAP[key]
    mat = bpy.data.materials.new(mname)
    mat.use_nodes = True
    if alpha_cutout and hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_v_img(fname)
    tex.interpolation = "Closest"

    col_out = tex.outputs["Color"]
    if tint is not None and not emission:
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs[7].default_value = (*tint, 1.0)
        nt.links.new(col_out, mix.inputs[6])
        col_out = mix.outputs[2]

    nt.links.new(col_out, bsdf.inputs["Base Color"])
    if alpha_cutout:
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])

    if emission > 0.0 and "Emission Color" in bsdf.inputs:
        if tint is not None:
            bsdf.inputs["Emission Color"].default_value = (*tint, 1.0)
        else:
            nt.links.new(col_out, bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission

    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def make_vanilla_poppy(name="RedPoppy", loc=(0.0, 0.0, 0.0), scale=1.0, glow=0.75):
    """Official vanilla 26.1.1 poppy.png on crossed alpha-cutout planes."""
    import math
    col = bpy.data.collections.get("RP_Nature") or bpy.context.scene.collection
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    root.location = loc
    root.scale = (scale, scale, scale)

    mat = vanilla_block_mat("poppy", f"vmat_poppy_{glow:.2f}", roughness=0.75, emission=glow, alpha_cutout=True)
    h, hw = 0.62, 0.31
    for i, ang in enumerate((45.0, -45.0)):
        mkey = f"rp_vpoppy_plane_{i}"
        mesh = bpy.data.meshes.get(mkey)
        if mesh is None:
            mesh = bpy.data.meshes.new(mkey)
            mesh.from_pydata([(-hw, 0, 0), (hw, 0, 0), (hw, 0, h), (-hw, 0, h)], [], [(0, 1, 2, 3)])
            uv = mesh.uv_layers.new(name="UVMap")
            for li, uvc in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
                uv.data[li].uv = uvc
            mesh.update()
        obj = bpy.data.objects.new(f"{name}_p{i}", mesh)
        col.objects.link(obj)
        obj.data.materials.append(mat)
        obj.rotation_euler = (0.0, 0.0, math.radians(ang))
        obj.parent = root
    return root


V_ITEM_DIR = (
    Path(__file__).resolve().parent.parent
    / "reference"
    / "vanilla_26.1.1"
    / "assets"
    / "minecraft"
    / "textures"
    / "item"
)


def make_vanilla_item_prop(item_key: str, name: str, loc=(0.0, 0.0, 0.0), scale: float = 1.0, yaw_deg: float = 0.0, pitch_deg: float = 0.0, glow: float = 0.12):
    """Official vanilla 26.1.1 item PNG (bone, sweet_berries, bread) as a crisp upright cutout card."""
    import math
    fname = f"{item_key}.png"
    path = V_ITEM_DIR / fname
    if not path.exists():
        raise FileNotFoundError(f"Missing vanilla item texture: {path}")

    img = bpy.data.images.get(f"v26_item_{fname}")
    if img is None:
        img = bpy.data.images.load(str(path))
        img.name = f"v26_item_{fname}"

    mname = f"vmat_item_{item_key}_{glow:.2f}"
    mat = bpy.data.materials.get(mname)
    if mat is None:
        mat = bpy.data.materials.new(mname)
        mat.use_nodes = True
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Roughness"].default_value = 0.72
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.05
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.interpolation = "Closest"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        if glow > 0.0 and "Emission Color" in bsdf.inputs:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = glow
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    col = bpy.data.collections.get("RP_Nature") or bpy.context.scene.collection
    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    root.location = loc
    root.rotation_euler = (math.radians(pitch_deg), 0.0, math.radians(yaw_deg))
    root.scale = (scale, scale, scale)

    hw, h = 0.28, 0.56
    mkey = f"rp_vitem_quad_{item_key}"
    mesh = bpy.data.meshes.get(mkey)
    if mesh is None:
        mesh = bpy.data.meshes.new(mkey)
        mesh.from_pydata([(-hw, 0, -hw), (hw, 0, -hw), (hw, 0, h - hw), (-hw, 0, h - hw)], [], [(0, 1, 2, 3)])
        uv = mesh.uv_layers.new(name="UVMap")
        for li, uvc in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uv.data[li].uv = uvc
        mesh.update()

    # Crossed slightly thicker card so it's readable from any camera angle
    for i, ang in enumerate((0.0, 90.0)):
        obj = bpy.data.objects.new(f"{name}_p{i}", mesh)
        col.objects.link(obj)
        obj.data.materials.append(mat)
        obj.rotation_euler = (0.0, 0.0, math.radians(ang))
        obj.parent = root
    return root
