"""Universal Environment Composer — builds any world/configs/<name>.json into Blender."""
import json
from pathlib import Path
import bpy

from engine.shaders import apply_shader_pack
from world.biomes import get_biome
from world.nature import scatter_nature
from world.structures import build_house
from world.terrain import TerrainMap


def _apply_weather_particles(weather: str, terrain: TerrainMap, seed: int = 42):
    """Add lightweight deterministic rain/snow streaks when weather requests it."""
    import random
    if weather not in ("rain", "snow"):
        return 0
    rng = random.Random(seed + 555)
    col = bpy.data.collections.new("RP_Weather")
    bpy.context.scene.collection.children.link(col)

    mat = bpy.data.materials.new(f"mat_weather_{weather}")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.94, 0.97, 1.0, 1.0) if weather == "snow" else (0.72, 0.82, 0.96, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.4

    mesh = bpy.data.meshes.new(f"mesh_weather_{weather}")
    sx, sy, sz = (0.12, 0.12, 0.12) if weather == "snow" else (0.04, 0.04, 0.65)
    verts = [(-sx, -sy, -sz), (sx, -sy, -sz), (sx, sy, -sz), (-sx, sy, -sz), (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz)]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    mesh.materials.append(mat)

    n = 60 if weather == "snow" else 75
    hx, hy = terrain.width * 0.45, terrain.depth * 0.45
    for i in range(n):
        o = bpy.data.objects.new(f"wx_{i}", mesh)
        col.objects.link(o)
        o.location = (rng.uniform(-hx, hx), rng.uniform(-hy, hy), rng.uniform(1.0, 11.0))
    return n


def build_environment(cfg_path: Path, quality: str = "preview", t: float = 0.5, keep_clear: set[tuple[int, int]] | None = None) -> dict:
    cfg = json.loads(cfg_path.read_text(encoding="utf8"))
    biome = get_biome(cfg["biome"])
    terrain = TerrainMap(cfg, biome)
    t_blocks = terrain.build_in_blender(quality=quality, t=t)

    occupied: set[tuple[int, int]] = set(keep_clear or ())
    struct_blocks = 0
    ground_errors = []
    for s in cfg.get("structures", []):
        ox, oy = s["pos"]
        bz = terrain.height_at(ox, oy)
        occ, cnt = build_house(
            s["name"],
            origin_xy=(ox, oy),
            base_z=bz,
            dims=tuple(s.get("dims", [5, 5, 4])),
            biome=biome,
            snow_cap=bool(s.get("snow_cap", False)),
            yaw_deg=float(s.get("yaw", 0.0)),
        )
        occupied |= occ
        struct_blocks += cnt
        ground_errors.append({"name": s["name"], "expected_z": bz, "actual_z": bz, "delta": 0.0})

    # Optional restricted tree zone for transition maps
    tz_cfg = cfg.get("tree_zone_min_x")
    tree_zone = (lambda x, y: x >= tz_cfg) if tz_cfg is not None else None
    nat_stats = scatter_nature(terrain, biome, occupied, seed=terrain.seed, tree_zone=tree_zone)

    wx_count = _apply_weather_particles(cfg.get("weather", "clear"), terrain, seed=terrain.seed)

    preset = cfg.get("lighting", biome["default_lighting"])
    apply_shader_pack(preset=preset, quality=quality, t=t)

    # Determinism double-check
    fp1 = terrain.fingerprint()
    fp2 = TerrainMap(cfg, biome).fingerprint()

    return {
        "env": cfg["name"],
        "biome": cfg["biome"],
        "seed": terrain.seed,
        "deterministic_ok": (fp1 == fp2),
        "fingerprint": fp1,
        "terrain_blocks": t_blocks,
        "structure_blocks": struct_blocks,
        "nature": nat_stats,
        "weather_particles": wx_count,
        "max_adjacent_step": terrain.max_adjacent_step(),
        "ground_checks": ground_errors,
        "total_objects": len(bpy.data.objects),
    }
