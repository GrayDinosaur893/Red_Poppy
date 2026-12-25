"""Deterministic nature & prop scatter (trees, poppies, rocks) with overlap avoidance."""
import random
import bpy
from assets.props import _box_mesh
from world.vanilla_mats import make_vanilla_poppy, vanilla_block_mat


def _spawn_linked(col, name, mesh, mat, loc, parent=None):
    o = bpy.data.objects.new(name, mesh)
    col.objects.link(o)
    o.location = loc
    if parent is not None:
        o.parent = parent
    if mat is not None:
        if len(o.data.materials) == 0:
            o.data.materials.append(mat)
        o.material_slots[0].link = "OBJECT"
        o.material_slots[0].material = mat
    return o


def build_tree(col, name: str, loc: tuple[float, float, float], height: int, biome: dict, snow_cap: bool = False):
    unit = bpy.data.meshes.get("rp_terrain_unit_block") or _box_mesh("rp_terrain_unit_block", (1.0, 1.0, 1.0), uv_tile=False)
    m_log = vanilla_block_mat("oak_log", "mat_env_log")
    m_leaf = vanilla_block_mat("leaves", "mat_env_leaf", alpha_cutout=True)
    m_snow = vanilla_block_mat("snow", "mat_env_snow")

    root = bpy.data.objects.new(name, None)
    col.objects.link(root)
    root.location = loc

    count = 0
    for z in range(height):
        _spawn_linked(col, f"{name}_t_{z}", unit, m_log, (0, 0, z + 0.5), parent=root)
        count += 1
    for dz, rad in ((height - 1, 2), (height, 2), (height + 1, 1)):
        for dx in range(-rad, rad + 1):
            for dy in range(-rad, rad + 1):
                if abs(dx) == rad and abs(dy) == rad and dz == height:
                    continue
                if dx == 0 and dy == 0 and dz < height:
                    continue
                _spawn_linked(col, f"{name}_l_{dx}_{dy}_{dz}", unit, m_leaf, (dx, dy, dz + 0.5), parent=root)
                count += 1
                if snow_cap and dz == height + 1:
                    _spawn_linked(col, f"{name}_s_{dx}_{dy}", unit, m_snow, (dx, dy, dz + 1.15), parent=root)
                    count += 1
    return count


def scatter_nature(terrain, biome: dict, occupied: set[tuple[int, int]], seed: int = 42, tree_zone=None) -> dict:
    rng = random.Random(seed + 901)
    col = bpy.data.collections.get("RP_Nature")
    if col is None:
        col = bpy.data.collections.new("RP_Nature")
        bpy.context.scene.collection.children.link(col)

    unit = bpy.data.meshes.get("rp_terrain_unit_block") or _box_mesh("rp_terrain_unit_block", (1.0, 1.0, 1.0), uv_tile=False)
    m_rock = vanilla_block_mat("cobble", "mat_env_stone")

    stats = {"trees": 0, "poppies": 0, "rocks": 0, "blocks": 0, "overlaps": 0}
    used = set(occupied) | set(terrain.paths) | set(terrain.water_cells)

    for (x, y), h in sorted(terrain.heights.items()):
        if (x, y) in used:
            continue
        if tree_zone is not None and not tree_zone(x, y):
            continue
        # Keep 1-block clear border from map edges for trees
        hx, hy = terrain.width // 2, terrain.depth // 2
        near_edge = (abs(x) >= hx - 2 or abs(y) >= hy - 2)
        snow_here = biome.get("snow_enabled", False) and terrain.snow_line is not None and h >= terrain.snow_line

        r = rng.random()
        if not near_edge and r < biome.get("tree_density", 0.04):
            # Ensure 3x3 clearance from existing trees/houses
            if any((x + dx, y + dy) in used for dx in range(-1, 2) for dy in range(-1, 2)):
                continue
            th = rng.choice((3, 4, 5))
            stats["blocks"] += build_tree(col, f"tree_{x}_{y}", (x, y, h), th, biome, snow_cap=snow_here)
            for dx in range(-1, 2):
                for dy in range(-1, 2):
                    used.add((x + dx, y + dy))
            stats["trees"] += 1
        elif r < biome.get("tree_density", 0.04) + biome.get("flower_density", 0.05) and not snow_here:
            make_vanilla_poppy(f"poppy_{x}_{y}", loc=(x, y, h), scale=0.85, glow=0.65)
            used.add((x, y))
            stats["poppies"] += 1
        elif r < biome.get("tree_density", 0.04) + biome.get("flower_density", 0.05) + biome.get("rock_density", 0.02):
            _spawn_linked(col, f"rock_{x}_{y}", unit, m_rock, (x, y, h + 0.32)).scale = (0.72, 0.65, 0.64)
            used.add((x, y))
            stats["rocks"] += 1

    return stats
