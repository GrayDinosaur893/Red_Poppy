"""Full panoramic vanilla Minecraft backdrop for story scenes (zero empty floating slab edges!).

Adds (all linked-mesh instances for RTX 4050 6GB VRAM):
  - Wide green plains skirt extending far past camera frustum (110x110)
  - Tall terraced stone/grass foothills rising into SNOW-CAPPED mountain peaks (+Y behind village)
  - Distant oak forest treeline wrapping -X and +X flanks
  - Scattered background poppies & cobble boulders
"""
import random
import bpy
from assets.props import _box_mesh
from world.nature import build_tree
from world.vanilla_mats import make_vanilla_poppy, vanilla_block_mat


def _spawn(col, name, mesh, mat, loc, scale=(1.0, 1.0, 1.0)):
    o = bpy.data.objects.new(name, mesh)
    col.objects.link(o)
    o.location = loc
    o.scale = scale
    if len(o.data.materials) == 0:
        o.data.materials.append(mat)
    o.material_slots[0].link = "OBJECT"
    o.material_slots[0].material = mat
    return o


def build_full_backdrop(seed: int = 77):
    rng = random.Random(seed)
    col = bpy.data.collections.new("RP_Backdrop")
    bpy.context.scene.collection.children.link(col)

    m_grass = vanilla_block_mat("grass_top", "mat_env_grass_top")
    m_stone = vanilla_block_mat("cobble", "mat_env_stone")
    m_snow = vanilla_block_mat("snow", "mat_env_snow")
    m_log = vanilla_block_mat("oak_log", "mat_env_log")
    m_leaf = vanilla_block_mat("leaves", "mat_env_leaf", alpha_cutout=True)
    biome_bg = {"log_tex": "oak_log", "leaf_tex": "leaves", "snow_tex": "snow", "stone_tex": "cobble"}

    unit = bpy.data.meshes.get("rp_terrain_unit_block") or _box_mesh("rp_terrain_unit_block", (1.0, 1.0, 1.0), uv_tile=False)

    # 1. Expansive tiled grass horizon skirt sitting flush at z=-0.05 (under the central 22x22 village)
    skirt_mesh = _box_mesh("rp_bg_plains_skirt", (120.0, 120.0, 0.2), uv_tile=True)
    _spawn(col, "BG_PlainsSkirt", skirt_mesh, m_grass, (0.0, 8.0, -0.18))

    # 2. Tall terraced snowy mountain peaks behind the village (+Y) and curving around sides
    peaks = [
        (-28.0, 32.0, 18.0, 16.0),
        (-14.0, 36.0, 26.0, 18.0),
        (2.0,   38.0, 30.0, 20.0),
        (18.0,  34.0, 24.0, 18.0),
        (33.0,  28.0, 19.0, 16.0),
        (-36.0, 16.0, 15.0, 15.0),
        (36.0,  14.0, 16.0, 15.0),
    ]
    for i, (px, py, ph, pw) in enumerate(peaks):
        # Lower green foothill tier
        foot_h = ph * 0.34
        _spawn(col, f"MtnFoot_{i}", unit, m_grass, (px, py, foot_h * 0.5 - 0.1), (pw * 1.25, pw * 1.15, foot_h))
        # Mid rocky mountain body
        mid_h = ph * 0.44
        _spawn(col, f"MtnRock_{i}", unit, m_stone, (px, py, foot_h + mid_h * 0.5 - 0.1), (pw * 0.88, pw * 0.82, mid_h))
        # Upper terraced snowy peak (snow ONLY on peaks!)
        top_h = ph * 0.24
        _spawn(col, f"MtnSnow1_{i}", unit, m_snow, (px, py, foot_h + mid_h + top_h * 0.45 - 0.1), (pw * 0.58, pw * 0.54, top_h * 0.9))
        _spawn(col, f"MtnSnow2_{i}", unit, m_snow, (px, py, foot_h + mid_h + top_h * 1.10 - 0.1), (pw * 0.32, pw * 0.30, top_h * 0.55))

    # 3. Lush oak forest tree line wrapping behind & beside the village
    tree_spots = [
        (-16, 12), (-12, 16), (-7, 19), (-2, 18), (4, 19), (9, 17), (15, 14),
        (-18, 4), (-16, -3), (-19, -8), (16, 6), (17, -2), (18, -8),
        (-11, 22), (0, 23), (12, 22), (21, 12), (-22, 11),
    ]
    for tx, ty in tree_spots:
        th = rng.choice((3, 4, 5))
        build_tree(col, f"bg_tree_{tx}_{ty}", (tx, ty, 0.0), th, biome_bg, snow_cap=False)

    # 4. Distant cobblestone boulders & meadow flowers outside central village
    for i in range(18):
        bx = rng.uniform(-20, 20)
        by = rng.uniform(10, 24) if i < 12 else rng.uniform(-14, 6)
        if abs(bx) < 11 and abs(by) < 11:
            continue
        _spawn(col, f"bg_rock_{i}", unit, m_stone, (bx, by, 0.4), (rng.uniform(0.8, 1.8), rng.uniform(0.8, 1.6), rng.uniform(0.7, 1.3)))
    for i in range(20):
        fx = rng.uniform(-18, 18)
        fy = rng.uniform(11, 22)
        make_vanilla_poppy(f"bg_poppy_{i}", loc=(fx, fy, 0.0), scale=rng.uniform(0.85, 1.05), glow=0.45)

    return len(col.objects)
