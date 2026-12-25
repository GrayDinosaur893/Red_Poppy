"""Authentic vanilla Minecraft village hut builder using real 26.1.1 textures & stair roofs.

Uses:
  - cobblestone foundation & L-shaped roof stairs
  - oak_log / spruce_log corner pillars
  - oak_planks / spruce_planks walls + solid wooden gable fills
  - real oak_door_top / oak_door_bottom (or spruce_door_*) recessed door
  - real clear alpha-cutout glass.png windows (NO fake yellow glowing slabs!)
  - warm BSL BLOCKLIGHT (255, 212, 160) interior point light shining through glass
"""
import math
import bpy
from assets.props import _box_mesh
from world.vanilla_mats import vanilla_block_mat


def _make_stair_mesh(name: str):
    """Half-step L-shaped vanilla stair mesh (bottom slab + back half-step, facing +X)."""
    mesh = bpy.data.meshes.get(name)
    if mesh is not None:
        return mesh
    # Built from two merged axis-aligned boxes: bottom full (z=-0.5..0.0) + upper step (x=0..0.5, z=0..0.5)
    verts = [
        # Bottom half (-0.5..0.5 x, -0.5..0.5 y, -0.5..0.0 z)
        (-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0.5, 0.5, -0.5), (-0.5, 0.5, -0.5),
        (-0.5, -0.5,  0.0), (0.5, -0.5,  0.0), (0.5, 0.5,  0.0), (-0.5, 0.5,  0.0),
        # Upper step (0.0..0.5 x, -0.5..0.5 y, 0.0..0.5 z)
        (0.0, -0.5, 0.0), (0.5, -0.5, 0.0), (0.5, 0.5, 0.0), (0.0, 0.5, 0.0),
        (0.0, -0.5, 0.5), (0.5, -0.5, 0.5), (0.5, 0.5, 0.5), (0.0, 0.5, 0.5),
    ]
    faces = [
        # Bottom slab
        (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0),
        # Top step
        (8, 9, 13, 12), (9, 10, 14, 13), (10, 11, 15, 14), (11, 8, 12, 15), (12, 13, 14, 15),
    ]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    uv = mesh.uv_layers.new(name="UVMap")
    for fi, poly in enumerate(mesh.polygons):
        quad = ((0, 0), (1, 0), (1, 1), (0, 1))
        for k, li in enumerate(poly.loop_indices):
            uv.data[li].uv = quad[k]
    mesh.update()
    return mesh


def build_house(
    name: str,
    origin_xy: tuple[int, int],
    base_z: int,
    dims=(5, 5, 4),
    biome: dict | None = None,
    snow_cap: bool = False,
    yaw_deg: float = 0.0,
) -> tuple[set[tuple[int, int]], int]:
    """Build an authentic vanilla Minecraft plains/spruce village hut."""
    b = biome or {}
    ox, oy = origin_xy
    w, d, h = dims
    is_snow = snow_cap or b.get("snow_enabled", False)

    col = bpy.data.collections.get("RP_Structures")
    if col is None:
        col = bpy.data.collections.new("RP_Structures")
        bpy.context.scene.collection.children.link(col)

    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    root.location = (ox, oy, base_z)
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))

    unit = bpy.data.meshes.get("rp_terrain_unit_block") or _box_mesh("rp_terrain_unit_block", (1.0, 1.0, 1.0), uv_tile=False)
    stair_mesh = _make_stair_mesh("rp_vanilla_stair")
    door_mesh = bpy.data.meshes.get("rp_door_panel") or _box_mesh("rp_door_panel", (1.0, 0.19, 1.0), uv_tile=False)

    m_cob = vanilla_block_mat("cobble", "mat_env_stone")
    m_wood = vanilla_block_mat("spruce_planks" if is_snow else "oak_planks", f"mat_env_wood_{'sp' if is_snow else 'oak'}")
    m_log = vanilla_block_mat("spruce_log" if is_snow else "oak_log", f"mat_env_log_{'sp' if is_snow else 'oak'}")
    m_door_t = vanilla_block_mat("spruce_door_top" if is_snow else "oak_door_top", f"mat_door_t_{'sp' if is_snow else 'oak'}", alpha_cutout=True)
    m_door_b = vanilla_block_mat("spruce_door_bot" if is_snow else "oak_door_bot", f"mat_door_b_{'sp' if is_snow else 'oak'}", alpha_cutout=True)
    m_glass = vanilla_block_mat("glass", "mat_env_glass", roughness=0.08, alpha_cutout=True)
    m_snow = vanilla_block_mat("snow", "mat_env_snow")
    m_craft = vanilla_block_mat("craft_front", "mat_env_craft")
    m_furn = vanilla_block_mat("furnace_on", "mat_env_furnace_on", emission=0.45)

    def _blk(tag, mat, lx, ly, lz, mesh=unit, rot_z=0.0):
        o = bpy.data.objects.new(f"{name}_{tag}", mesh)
        col.objects.link(o)
        o.parent = root
        o.location = (lx, ly, lz + 0.5)
        if rot_z:
            o.rotation_euler = (0.0, 0.0, math.radians(rot_z))
        if len(o.data.materials) == 0:
            o.data.materials.append(mat)
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = mat
        return o

    hx, hy = w // 2, d // 2
    count = 0

    # Foundation + walls
    for z in range(h):
        for x in range(-hx, hx + 1):
            for y in range(-hy, hy + 1):
                is_edge = (x in (-hx, hx) or y in (-hy, hy))
                if not is_edge and z > 0:
                    continue
                is_corner = (x in (-hx, hx) and y in (-hy, hy))
                # Front recessed real wooden door (-Y center, z=0..1)
                if y == -hy and x == 0 and z in (0, 1):
                    d_mat = m_door_b if z == 0 else m_door_t
                    _blk(f"door_{z}", d_mat, x, y + 0.28, z, mesh=door_mesh)
                    count += 1
                    continue
                # Clear alpha-cutout vanilla glass windows (front flanking door & sides, z=1)
                if z == 1 and (
                    (y == -hy and abs(x) == 1)
                    or (x in (-hx, hx) and y == 0)
                ):
                    _blk(f"glass_{x}_{y}_{z}", m_glass, x, y, z)
                    count += 1
                    continue
                mat = m_cob if z == 0 else (m_log if is_corner else m_wood)
                _blk(f"w_{x}_{y}_{z}", mat, x, y, z)
                count += 1

    # Cozy interior furniture + warm BSL BLOCKLIGHT point lamp shining through glass
    _blk("craft", m_craft, -hx + 1, hy - 1, 1)
    _blk("furnace", m_furn, hx - 1, hy - 1, 1)
    ldata = bpy.data.lights.new(f"{name}_lamp", type="POINT")
    ldata.energy = 38.0
    ldata.color = (1.00, 0.83, 0.63)  # BSL BLOCKLIGHT (255, 212, 160)
    ldata.shadow_soft_size = 0.28
    lobj = bpy.data.objects.new(f"{name}_lamp", ldata)
    col.objects.link(lobj)
    lobj.parent = root
    lobj.location = (0.0, 0.0, 2.2)

    # Cobblestone L-shaped stair pitched roof + filled wooden gable walls
    layers = hx + 2
    for rz in range(layers):
        rx_max = hx + 1 - rz
        if rx_max < 0:
            break
        for y in range(-hy - 1, hy + 2):
            if rx_max == 0:
                _blk(f"r_cap_{y}_{rz}", m_snow if snow_cap else m_cob, 0, y, h + rz)
                count += 1
            else:
                rmat = m_snow if (snow_cap and rz >= 1) else m_cob
                _blk(f"rl_{y}_{rz}", rmat, -rx_max, y, h + rz, mesh=stair_mesh, rot_z=0.0)
                _blk(f"rr_{y}_{rz}", rmat, rx_max, y, h + rz, mesh=stair_mesh, rot_z=180.0)
                count += 2
        if rx_max > 1:
            for gy in (-hy, hy):
                for gx in range(-rx_max + 1, rx_max):
                    _blk(f"g_{gx}_{gy}_{rz}", m_wood, gx, gy, h + rz)
                    count += 1

    occupied = set()
    for x in range(ox - hx - 1, ox + hx + 2):
        for y in range(oy - hy - 1, oy + hy + 2):
            occupied.add((x, y))
    return occupied, count
