"""Voxel material helpers (Closest interpolation, 1 block = 16 px) and props."""
from pathlib import Path
import bpy

TEX_DIR = Path(__file__).resolve().parent / "tex"


def _load_image(name: str):
    key = f"{name}.png"
    img = bpy.data.images.get(key)
    if img is None:
        path = TEX_DIR / key
        if not path.exists():
            raise FileNotFoundError(f"Missing texture: {path}")
        img = bpy.data.images.load(str(path))
        img.name = key
    return img


def pixel_mat(tex_name: str, mat_name: str | None = None, roughness: float = 0.88, emission: float = 0.0):
    mname = mat_name or f"mat_{tex_name}"
    mat = bpy.data.materials.get(mname)
    if mat is not None:
        return mat
    mat = bpy.data.materials.new(mname)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.12

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = _load_image(tex_name)
    tex.interpolation = "Closest"

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if emission > 0.0 and "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def swap_mat_texture(mat, tex_name: str):
    if not mat or not mat.use_nodes:
        return
    for node in mat.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            node.image = _load_image(tex_name)
            node.interpolation = "Closest"
            break


def _box_mesh(name: str, size=(1.0, 1.0, 1.0), uv_tile: bool = False):
    """Create a box mesh with clean UVs on every face.
    If uv_tile=True, repeats UVs in world units (1 unit = 1 16x16 block tile).
    """
    sx, sy, sz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
    verts = [
        (-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
        (-sx, -sy,  sz), (sx, -sy,  sz), (sx, sy,  sz), (-sx, sy,  sz),
    ]
    faces = [
        (0, 1, 5, 4),  # front (-Y)
        (1, 2, 6, 5),  # right (+X)
        (2, 3, 7, 6),  # back (+Y)
        (3, 0, 4, 7),  # left (-X)
        (4, 5, 6, 7),  # top (+Z)
        (3, 2, 1, 0),  # bottom (-Z)
    ]
    face_uv_dims = [
        (size[0], size[2]),  # front
        (size[1], size[2]),  # right
        (size[0], size[2]),  # back
        (size[1], size[2]),  # left
        (size[0], size[1]),  # top
        (size[0], size[1]),  # bottom
    ]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for fi, poly in enumerate(mesh.polygons):
        u_max, v_max = face_uv_dims[fi] if uv_tile else (1.0, 1.0)
        quad_uvs = [(0.0, 0.0), (u_max, 0.0), (u_max, v_max), (0.0, v_max)]
        for k, li in enumerate(poly.loop_indices):
            uv_layer.data[li].uv = quad_uvs[k]
    mesh.update()
    return mesh


def make_box_obj(name: str, size=(1.0, 1.0, 1.0), mat=None, loc=(0.0, 0.0, 0.0), parent=None, mesh_key=None, uv_tile: bool = False):
    if mesh_key and mesh_key in bpy.data.meshes:
        mesh = bpy.data.meshes[mesh_key]
    else:
        mesh = _box_mesh(mesh_key or f"mesh_{name}", size, uv_tile=uv_tile)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    if mat is not None:
        if len(obj.data.materials) == 0:
            obj.data.materials.append(mat)
        else:
            obj.material_slots[0].link = "OBJECT"
            obj.material_slots[0].material = mat
    if parent is not None:
        obj.parent = parent
    return obj


def make_grass_block(name="GrassBlock", loc=(0.0, 0.0, 0.5), size=1.0):
    """Single 16x16 textured test block (top grass, side grass/dirt, bottom dirt)."""
    mesh = _box_mesh(f"mesh_{name}", (size, size, size))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = loc

    m_side = pixel_mat("grass_side")
    m_top = pixel_mat("grass_top")
    m_bot = pixel_mat("dirt")
    obj.data.materials.append(m_side)
    obj.data.materials.append(m_top)
    obj.data.materials.append(m_bot)

    for poly in obj.data.polygons:
        if poly.normal.z > 0.5:
            poly.material_index = 1
        elif poly.normal.z < -0.5:
            poly.material_index = 2
        else:
            poly.material_index = 0
    return obj


def make_red_poppy(name="RedPoppy", loc=(0.0, 0.0, 0.0), scale=1.0, parent=None, glow=0.8):
    """Authentic vanilla-style crossed-plane alpha-cutout 16x16 red poppy sprite."""
    import math
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    root.location = loc
    root.scale = (scale, scale, scale)
    if parent is not None:
        root.parent = parent

    mname = f"mat_poppy_sprite_{glow:.2f}"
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
        bsdf.inputs["Roughness"].default_value = 0.75
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = _load_image("poppy_sprite")
        tex.interpolation = "Closest"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        if glow > 0.0 and "Emission Color" in bsdf.inputs:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = glow
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Two intersecting vertical planes at +-45 deg (exact vanilla cross plant)
    h = 0.62
    hw = 0.31
    for i, ang in enumerate((45.0, -45.0)):
        mesh = bpy.data.meshes.new(f"mesh_{name}_{i}")
        verts = [(-hw, 0.0, 0.0), (hw, 0.0, 0.0), (hw, 0.0, h), (-hw, 0.0, h)]
        faces = [(0, 1, 2, 3)]
        mesh.from_pydata(verts, [], faces)
        uv = mesh.uv_layers.new(name="UVMap")
        for li, uvc in enumerate(((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))):
            uv.data[li].uv = uvc
        mesh.update()
        obj = bpy.data.objects.new(f"{name}_p{i}", mesh)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mat)
        obj.rotation_euler = (0.0, 0.0, math.radians(ang))
        obj.parent = root
    return root
