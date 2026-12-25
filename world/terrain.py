"""Deterministic seed-driven block heightmap terrain generator (linked-mesh instances for 6GB VRAM)."""
import hashlib
import math
import bpy
from assets.props import _box_mesh
from engine.shaders import make_water_material
from world.vanilla_mats import vanilla_block_mat


def _hash_noise(x: int, y: int, seed: int) -> float:
    """Smooth-ish deterministic pseudo-noise in [-1, 1]."""
    v = math.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453123
    return (v - math.floor(v)) * 2.0 - 1.0


def _fbm(x: float, y: float, seed: int) -> float:
    s1 = math.sin(x * 0.22 + seed * 0.7) * math.cos(y * 0.20 - seed * 0.4)
    s2 = math.sin((x + y) * 0.11 + seed * 1.3) * 0.65
    s3 = math.cos((x - y * 0.8) * 0.34 - seed * 0.9) * 0.30
    return (s1 + s2 + s3) / 1.95


class TerrainMap:
    """Integer voxel heightmap centered at (0, 0) with exact height queries & continuity checks."""

    def __init__(self, cfg: dict, biome: dict):
        self.cfg = cfg
        self.biome = biome
        self.seed = int(cfg.get("seed", 42))
        self.width = int(cfg.get("width", 24))
        self.depth = int(cfg.get("depth", 24))
        self.profile = cfg.get("terrain_profile", "plains")
        self.amplitude = float(cfg.get("amplitude", 1.5))
        self.snow_line = cfg.get("snow_line", None)
        self.water_level = cfg.get("water_level", None)
        self.heights: dict[tuple[int, int], int] = {}
        self.water_cells: set[tuple[int, int]] = set()
        self.paths: set[tuple[int, int]] = set()
        self._compute()

    def _bounds(self):
        hx, hy = self.width // 2, self.depth // 2
        return range(-hx, hx), range(-hy, hy)

    def _compute(self):
        xr, yr = self._bounds()
        for y in yr:
            for x in xr:
                if self.profile == "plains":
                    h = 0 if abs(x) <= 7 and abs(y) <= 7 else int(round(_fbm(x, y, self.seed) * self.amplitude * 0.6))
                elif self.profile == "mountain":
                    # Back ridge rises steeply (+Y) into snowy peaks while front stays buildable
                    ridge = max(0.0, (y + 2.0) / max(1.0, self.depth * 0.42))
                    h = int(round(ridge * self.amplitude * 2.2 + _fbm(x, y, self.seed) * 1.4))
                elif self.profile == "forest_river":
                    # Gentle forest banks with a winding carved river channel along X
                    river_y = math.sin(x * 0.25 + self.seed * 0.5) * 2.2
                    dist_r = abs(y - river_y)
                    if dist_r < 1.85:
                        h = -2
                        self.water_cells.add((x, y))
                    elif dist_r < 3.0:
                        h = 0
                    else:
                        h = int(round(max(0.0, _fbm(x, y, self.seed) * self.amplitude)))
                elif self.profile == "transition":
                    # Flat village left (-X), gentle forest + hill rise right (+X)
                    t = max(0.0, (x + 1.0) / max(1.0, self.width * 0.45))
                    h = int(round(t * self.amplitude * 1.4 + _fbm(x, y, self.seed) * (0.4 + t)))
                else:
                    h = int(round(_fbm(x, y, self.seed) * self.amplitude))
                self.heights[(x, y)] = h

        # Carve optional straight/meander dirt path coordinates from config
        for pspec in self.cfg.get("paths", []):
            x0, y0 = pspec["from"]
            x1, y1 = pspec["to"]
            w = int(pspec.get("width", 1))
            steps = max(abs(x1 - x0), abs(y1 - y0), 1)
            for s in range(steps + 1):
                px = int(round(x0 + (x1 - x0) * (s / steps)))
                py = int(round(y0 + (y1 - y0) * (s / steps)))
                for ox in range(w):
                    for oy in range(w):
                        cell = (px + ox, py + oy)
                        if cell in self.heights and cell not in self.water_cells:
                            self.paths.add(cell)

    def height_at(self, x: int, y: int) -> int:
        return self.heights.get((int(round(x)), int(round(y))), 0)

    def max_adjacent_step(self) -> int:
        worst = 0
        for (x, y), h in self.heights.items():
            for nx, ny in ((x + 1, y), (x, y + 1)):
                if (nx, ny) in self.heights:
                    worst = max(worst, abs(self.heights[(nx, ny)] - h))
        return worst

    def fingerprint(self) -> str:
        items = sorted(self.heights.items())
        raw = str((self.seed, self.profile, items)).encode("utf8")
        return hashlib.sha256(raw).hexdigest()[:16]

    def build_in_blender(self, quality: str = "preview", t: float = 0.0) -> int:
        """Build terrain blocks using shared linked meshes for low VRAM & fast EEVEE renders."""
        col = bpy.data.collections.new("RP_Terrain")
        bpy.context.scene.collection.children.link(col)

        block_mesh = _box_mesh("rp_terrain_unit_block", (1.0, 1.0, 1.0), uv_tile=False)
        water_mesh = _box_mesh("rp_water_unit_slab", (1.0, 1.0, 0.85), uv_tile=False)

        m_grass_top = vanilla_block_mat("grass_top", "mat_env_grass_top")
        m_grass_side = vanilla_block_mat("grass_side", "mat_env_grass_side")
        m_dirt = vanilla_block_mat("dirt", "mat_env_sub")
        m_path = vanilla_block_mat("path", "mat_env_path")
        m_snow = vanilla_block_mat("snow", "mat_env_snow")
        m_stone = vanilla_block_mat("cobble", "mat_env_stone")
        m_water = make_water_material(t=t, quality=quality)

        # Build dedicated grass-block mesh (multi-material top/side/bottom)
        g_mesh = _box_mesh("rp_grass_unit_block", (1.0, 1.0, 1.0), uv_tile=False)
        g_mesh.materials.append(m_grass_side)
        g_mesh.materials.append(m_grass_top)
        g_mesh.materials.append(m_dirt)
        for poly in g_mesh.polygons:
            if poly.normal.z > 0.5:
                poly.material_index = 1
            elif poly.normal.z < -0.5:
                poly.material_index = 2
            else:
                poly.material_index = 0

        def _spawn(name, mesh, mat, loc):
            obj = bpy.data.objects.new(name, mesh)
            col.objects.link(obj)
            obj.location = loc
            if mat is not None:
                if len(obj.data.materials) == 0:
                    obj.data.materials.append(mat)
                obj.material_slots[0].link = "OBJECT"
                obj.material_slots[0].material = mat
            return obj

        count = 0
        for (x, y), h in self.heights.items():
            use_snow = (
                self.biome.get("snow_enabled", False)
                and self.snow_line is not None
                and h >= self.snow_line
            )
            if (x, y) in self.paths:
                _spawn(f"b_p_{x}_{y}", block_mesh, m_path, (x, y, h - 0.5))
            elif use_snow:
                _spawn(f"b_s_{x}_{y}", block_mesh, m_snow, (x, y, h - 0.5))
            elif h <= -2:
                _spawn(f"b_d_{x}_{y}", block_mesh, m_dirt, (x, y, h - 0.5))
            else:
                obj = bpy.data.objects.new(f"b_g_{x}_{y}", g_mesh)
                col.objects.link(obj)
                obj.location = (x, y, h - 0.5)
            count += 1

            # Fill single exposed side column if neighbor drops by >= 2
            min_n = min(self.heights.get((x + dx, y + dy), h) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            for fill_z in range(min_n, h - 1):
                mat_fill = m_stone if (use_snow or fill_z < -1) else m_dirt
                _spawn(f"b_f_{x}_{y}_{fill_z}", block_mesh, mat_fill, (x, y, fill_z + 0.5))
                count += 1

        if self.water_level is not None:
            for (x, y) in self.water_cells:
                _spawn(f"w_{x}_{y}", water_mesh, m_water, (x, y, self.water_level - 0.58))
                count += 1

        return count
