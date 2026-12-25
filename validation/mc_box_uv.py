"""Reusable authentic Minecraft Java box-UV entity builder with built-in joint pivots (NO armatures).

Maps every face of every box directly onto the exact pixel rectangle in the official
vanilla entity texture atlas using standard Minecraft ModelPart.Cube box-UV layout:

  Atlas region starting at (u, v) for a box of pixel size (w, h, d):
    top    : (u + d,         v,     w, d)
    bottom : (u + d + w,     v,     w, d)
    right  : (u,             v + d, d, h)
    front  : (u + d,         v + d, w, h)
    left   : (u + d + w,     v + d, d, h)
    back   : (u + d + w + d, v + d, w, h)

Supports optional `joints` in the JSON spec:
  "joints": {
    "right_shoulder": {"pivot_px": [-11, 0, 31], "parent": "root"}
  }
and optional `"joint": "right_shoulder"` on any part.
Parts are positioned in world-relative pixel coordinates at rest, then parented
under their joint empty so rest geometry & UVs stay 100% pixel-identical to vanilla.

1 block = 16 px (1 px = 1/16 Blender unit). Always Closest interpolation.
"""
import json
from pathlib import Path
import bpy

PX = 1.0 / 16.0


def load_atlas_material(tex_path: Path, mat_name: str, roughness: float = 0.88):
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    img_name = tex_path.name
    img = bpy.data.images.get(img_name)
    if img is None:
        img = bpy.data.images.load(str(tex_path))
        img.name = img_name

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.08

    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"

    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, img.size[0], img.size[1]


def _uv_rect(u0, v0, rw, rh, atlas_w, atlas_h):
    """Convert top-left pixel rectangle to Blender bottom-left UV quad (bl, br, tr, tl)."""
    u_min = u0 / atlas_w
    u_max = (u0 + rw) / atlas_w
    v_max = 1.0 - v0 / atlas_h
    v_min = 1.0 - (v0 + rh) / atlas_h
    return [(u_min, v_min), (u_max, v_min), (u_max, v_max), (u_min, v_max)]


def build_box_uv_part(
    name: str,
    size_px,
    uv_origin,
    atlas_w,
    atlas_h,
    mat,
    center_px=(0, 0, 0),
    parent=None,
    parent_pivot_px=(0, 0, 0),
):
    """Create a box mesh using exact Minecraft Java box-UV coordinates (front = -Y, up = +Z)."""
    w, h, d = size_px
    u, v = uv_origin
    sx, sy, sz = w * PX * 0.5, d * PX * 0.5, h * PX * 0.5

    verts = [
        (-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz),
        (-sx, -sy,  sz), (sx, -sy,  sz), (sx, sy,  sz), (-sx, sy,  sz),
    ]
    faces = [
        (0, 1, 5, 4),  # front (-Y)
        (1, 2, 6, 5),  # left (+X)
        (2, 3, 7, 6),  # back (+Y)
        (3, 0, 4, 7),  # right (-X)
        (4, 5, 6, 7),  # top (+Z)
        (3, 2, 1, 0),  # bottom (-Z)
    ]
    uvs = [
        _uv_rect(u + d,         v + d, w, h, atlas_w, atlas_h),  # front
        _uv_rect(u + d + w,     v + d, d, h, atlas_w, atlas_h),  # left (+X)
        _uv_rect(u + d + w + d, v + d, w, h, atlas_w, atlas_h),  # back
        _uv_rect(u,             v + d, d, h, atlas_w, atlas_h),  # right (-X)
        _uv_rect(u + d,         v,     w, d, atlas_w, atlas_h),  # top
        _uv_rect(u + d + w,     v,     w, d, atlas_w, atlas_h),  # bottom
    ]

    mesh = bpy.data.meshes.new(f"mesh_{name}")
    mesh.from_pydata(verts, [], faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for fi, poly in enumerate(mesh.polygons):
        for k, li in enumerate(poly.loop_indices):
            uv_layer.data[li].uv = uvs[fi][k]
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = (
        (center_px[0] - parent_pivot_px[0]) * PX,
        (center_px[1] - parent_pivot_px[1]) * PX,
        (center_px[2] - parent_pivot_px[2]) * PX,
    )
    obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    return obj


def build_from_spec(spec_path: Path, tex_path: Path, name: str | None = None, loc=(0, 0, 0)):
    spec = json.loads(spec_path.read_text(encoding="utf8"))
    ename = name or spec["entity"]
    mat, aw, ah = load_atlas_material(tex_path, f"mat_vanilla_{ename}")

    root = bpy.data.objects.new(f"rig_{ename}", None)
    bpy.context.collection.objects.link(root)
    root.location = loc

    joints_spec = spec.get("joints", {})
    joints = {"root": root}
    joint_pivots_px = {"root": (0.0, 0.0, 0.0)}

    # Create built-in joint pivot empties cleanly
    for jname, jinfo in joints_spec.items():
        parent_name = jinfo.get("parent", "root")
        parent_obj = joints[parent_name]
        parent_px = joint_pivots_px[parent_name]
        piv_px = tuple(jinfo["pivot_px"])

        jobj = bpy.data.objects.new(f"{ename}_{jname}", None)
        jobj.empty_display_size = 0.20
        bpy.context.collection.objects.link(jobj)
        jobj.parent = parent_obj
        jobj.location = (
            (piv_px[0] - parent_px[0]) * PX,
            (piv_px[1] - parent_px[1]) * PX,
            (piv_px[2] - parent_px[2]) * PX,
        )
        joints[jname] = jobj
        joint_pivots_px[jname] = piv_px

    parts = {"root": root, "joints": joints, "spec": spec, "material": mat}
    for pname, pinfo in spec["parts"].items():
        jname = pinfo.get("joint", "root")
        obj = build_box_uv_part(
            f"{ename}_{pname}",
            size_px=pinfo["size_px"],
            uv_origin=pinfo["uv"],
            atlas_w=aw,
            atlas_h=ah,
            mat=mat,
            center_px=pinfo["center_px"],
            parent=joints[jname],
            parent_pivot_px=joint_pivots_px[jname],
        )
        parts[pname] = obj
    return parts
