"""Optimized 16-chunk-scale Minecraft-style world builder (ZERO hundreds of thousands of objects!).

Architecture (1 block = 1 unit = 16x16 Closest pixels, world-unit UVs -> zero stretching!):
  1. HERO ZONE (32x32): Detailed village huts, dirt crossroads, farm plot, poppies, hero trees.
  2. MIDGROUND (96x96): Single merged voxel-stepped mesh per material (grass, stone, snow)
     with rolling hills and 7 tall terraced mountain peaks (snow strictly on summits!).
  3. OUTER HORIZON (512x512 total span / 256-block radius): Single lightweight tiled grass
     plane fading into BSL atmospheric haze so ZERO void or floating slab edge ever appears.
"""
import math
import random
import bpy
import bmesh
from mathutils import Vector

from assets.props import _box_mesh
from world.biomes import get_biome
from world.nature import build_tree
from world.structures import build_house
from world.vanilla_mats import make_vanilla_poppy, vanilla_block_mat

# 7 tall mountain peaks surrounding the rear/flanks of the village (+Y arc)
PEAKS = [
    (-38.0, 44.0, 22.0, 17.0),
    (-20.0, 50.0, 30.0, 20.0),
    (2.0,   54.0, 36.0, 23.0),
    (24.0,  48.0, 28.0, 19.0),
    (42.0,  40.0, 21.0, 16.0),
    (-48.0, 18.0, 17.0, 15.0),
    (48.0,  16.0, 18.0, 15.0),
]
SNOW_LINE = 15.5


def _terrain_height(x: float, y: float, seed: int = 77) -> int:
    """Deterministic integer voxel height (0 inside flat 32x32 hero village)."""
    if abs(x) <= 16 and abs(y) <= 16:
        return 0
    # Gentle rolling midground hills
    r_hero = max(0.0, math.hypot(x, y) - 16.0)
    hill_w = min(1.0, r_hero / 14.0)
    hills = (
        math.sin(x * 0.08 + seed * 0.5) * math.cos(y * 0.09 - seed * 0.3) * 3.5
        + math.sin((x - y) * 0.05 + seed) * 2.2
    ) * hill_w
    h = max(0.0, hills)

    # 7 terraced mountain peaks
    for px, py, ph, pr in PEAKS:
        d = math.hypot(x - px, y - py)
        if d < pr:
            u = 1.0 - d / pr
            # Crisp terraced cone falloff matching voxel mountains
            h = max(h, ph * (u ** 1.25))
    return int(round(h))


def _add_voxel_top_face(bm, uv_layer, x: float, y: float, z: float, step: float):
    v0 = bm.verts.new((x, y, z))
    v1 = bm.verts.new((x + step, y, z))
    v2 = bm.verts.new((x + step, y + step, z))
    v3 = bm.verts.new((x, y + step, z))
    f = bm.faces.new((v0, v1, v2, v3))
    uvs = ((x, y), (x + step, y), (x + step, y + step), (x, y + step))
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv


def _add_vertical_wall(bm, uv_layer, p0, p1, z_bot: float, z_top: float, u_len: float):
    if z_top <= z_bot:
        return
    v0 = bm.verts.new((p0[0], p0[1], z_bot))
    v1 = bm.verts.new((p1[0], p1[1], z_bot))
    v2 = bm.verts.new((p1[0], p1[1], z_top))
    v3 = bm.verts.new((p0[0], p0[1], z_top))
    f = bm.faces.new((v0, v1, v2, v3))
    uvs = ((0.0, z_bot), (u_len, z_bot), (u_len, z_top), (0.0, z_top))
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv


def _build_merged_midground(col, step: int = 2, half: int = 60, seed: int = 77) -> dict:
    """Build ONE merged mesh per material (grass, stone, snow) with exact world-unit UVs."""
    mats = {
        "grass": vanilla_block_mat("grass_top", "mat_w16_grass"),
        "stone": vanilla_block_mat("cobble", "mat_w16_stone"),
        "snow": vanilla_block_mat("snow", "mat_w16_snow"),
        "dirt": vanilla_block_mat("dirt", "mat_w16_dirt"),
    }
    bms = {k: bmesh.new() for k in mats}
    uvs = {k: bm.loops.layers.uv.new("UVMap") for k, bm in bms.items()}

    xs = list(range(-half, half, step))
    ys = list(range(-half, half, step))
    hgrid = {(x, y): _terrain_height(x + step * 0.5, y + step * 0.5, seed) for y in ys for x in xs}

    for (x, y), h in hgrid.items():
        if h >= SNOW_LINE:
            tk = "snow"
            wk = "stone"
        elif h >= 6:
            tk = "stone"
            wk = "stone"
        else:
            tk = "grass"
            wk = "dirt"
        _add_voxel_top_face(bms[tk], uvs[tk], x, y, float(h), float(step))

        # Only emit cliff walls where adjacent cell drops lower (saves huge geometry!)
        for dx, dy, p0, p1 in (
            (step, 0, (x + step, y), (x + step, y + step)),
            (-step, 0, (x, y + step), (x, y)),
            (0, step, (x + step, y + step), (x, y + step)),
            (0, -step, (x, y), (x + step, y)),
        ):
            nh = hgrid.get((x + dx, y + dy), 0)
            if nh < h:
                _add_vertical_wall(bms[wk], uvs[wk], p0, p1, float(nh), float(h), float(step))

    counts = {}
    for k, bm in bms.items():
        if len(bm.faces) == 0:
            bm.free()
            continue
        mesh = bpy.data.meshes.new(f"rp_w16_merged_{k}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"W16_Mid_{k}", mesh)
        col.objects.link(obj)
        obj.data.materials.append(mats[k])
        counts[k] = len(mesh.polygons)
    return counts


def build_16chunk_world(seed: int = 77) -> dict:
    """Build the complete environment-only 16-chunk-scale world (NO characters)."""
    rng = random.Random(seed)
    col = bpy.data.collections.new("RP_World16")
    bpy.context.scene.collection.children.link(col)

    # 1. Outer Horizon Skirt (512x512 blocks = 16-chunk radius, 1 single object, tiled UVs!)
    m_grass = vanilla_block_mat("grass_top", "mat_w16_grass")
    m_path = vanilla_block_mat("path", "mat_w16_path")
    horizon_mesh = _box_mesh("rp_w16_horizon_512", (512.0, 512.0, 0.2), uv_tile=True)
    ho = bpy.data.objects.new("W16_OuterHorizon_512", horizon_mesh)
    col.objects.link(ho)
    ho.location = (0.0, 0.0, -0.15)
    ho.data.materials.append(m_grass)

    # 2. Merged Midground + 7 Tall Terraced Snowy Peaks (only 3-4 mesh objects!)
    mid_faces = _build_merged_midground(col, step=2, half=64, seed=seed)

    # 3. Hero Zone (32x32): village dirt crossroads + 4 authentic vanilla huts + oak forest ring
    path_bm = bmesh.new()
    p_uv = path_bm.loops.layers.uv.new("UVMap")
    for px in range(-14, 15):
        for py in (-1, 0):
            _add_voxel_top_face(path_bm, p_uv, float(px), float(py), 0.02, 1.0)
    for py in range(-12, 13):
        for px in (-1, 0):
            _add_voxel_top_face(path_bm, p_uv, float(px), float(py), 0.02, 1.0)
    p_mesh = bpy.data.meshes.new("rp_w16_hero_paths")
    path_bm.to_mesh(p_mesh)
    path_bm.free()
    po = bpy.data.objects.new("W16_HeroPaths", p_mesh)
    col.objects.link(po)
    po.data.materials.append(m_path)

    plains_b = get_biome("plains")
    mtn_b = get_biome("snowy_mountain")
    build_house("hero_hut_nw", (-7, 6), 0, dims=(5, 5, 3), biome=plains_b, snow_cap=False)
    build_house("hero_hut_ne", (7, 6), 0, dims=(5, 5, 3), biome=plains_b, snow_cap=False)
    build_house("hero_hut_sw", (-8, -7), 0, dims=(5, 5, 3), biome=plains_b, snow_cap=False)
    build_house("hero_hut_ridge", (12, 18), _terrain_height(12, 18, seed), dims=(5, 5, 3), biome=mtn_b, snow_cap=True)

    # 4. Instanced oak forest surrounding the village (never blocking center crossroads)
    biome_tree = {"log_tex": "oak_log", "leaf_tex": "leaves", "snow_tex": "snow"}
    placed_trees = 0
    for i in range(64):
        ang = (i / 64.0) * math.tau + rng.uniform(-0.08, 0.08)
        rad = rng.uniform(14.5, 32.0)
        tx = int(round(math.cos(ang) * rad))
        ty = int(round(math.sin(ang) * rad))
        if abs(tx) < 12 and abs(ty) < 12:
            continue
        th_ground = _terrain_height(tx, ty, seed)
        if th_ground >= SNOW_LINE - 3:
            continue
        build_tree(col, f"w16_tree_{i}", (tx, ty, th_ground), rng.choice((3, 4, 5)), biome_tree, snow_cap=False)
        placed_trees += 1

    # 5. Scattered hero poppies along paths & meadow
    for i in range(36):
        fx = rng.uniform(-14.0, 14.0)
        fy = rng.uniform(-12.0, 12.0)
        if abs(fx) < 1.8 or abs(fy) < 1.8:
            continue
        make_vanilla_poppy(f"w16_poppy_{i}", loc=(fx, fy, 0.0), scale=rng.uniform(0.85, 1.05), glow=0.55)

    return {
        "outer_horizon_blocks": "512x512",
        "midground_faces": mid_faces,
        "trees_instanced": placed_trees,
        "blender_objects": len(bpy.data.objects),
        "peaks": len(PEAKS),
    }
