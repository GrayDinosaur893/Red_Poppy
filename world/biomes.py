"""Configurable biome definitions for the Universal Environment Framework."""

BIOMES = {
    "plains": {
        "surface_tex": "grass_top",
        "side_tex": "grass_side",
        "sub_tex": "dirt",
        "path_tex": "path",
        "wood_tex": "oak_planks",
        "log_tex": "dirt",
        "leaf_tex": "leaves",
        "stone_tex": "cobble",
        "snow_tex": "snow",
        "tree_density": 0.03,
        "flower_density": 0.08,
        "rock_density": 0.02,
        "snow_enabled": False,
        "default_lighting": "morning",
    },
    "forest": {
        "surface_tex": "grass_top",
        "side_tex": "grass_side",
        "sub_tex": "dirt",
        "path_tex": "path",
        "wood_tex": "oak_planks",
        "log_tex": "dirt",
        "leaf_tex": "leaves",
        "stone_tex": "cobble",
        "snow_tex": "snow",
        "tree_density": 0.075,
        "flower_density": 0.07,
        "rock_density": 0.04,
        "snow_enabled": False,
        "default_lighting": "forest",
    },
    "snowy_mountain": {
        "surface_tex": "grass_top",
        "side_tex": "grass_side",
        "sub_tex": "cobble",
        "path_tex": "cobble",
        "wood_tex": "oak_planks",
        "log_tex": "dirt",
        "leaf_tex": "leaves",
        "stone_tex": "cobble",
        "snow_tex": "snow",
        "tree_density": 0.05,
        "flower_density": 0.01,
        "rock_density": 0.06,
        "snow_enabled": True,
        "default_lighting": "golden_hour",
    },
    "riverbank": {
        "surface_tex": "grass_top",
        "side_tex": "grass_side",
        "sub_tex": "dirt",
        "path_tex": "path",
        "wood_tex": "oak_planks",
        "log_tex": "dirt",
        "leaf_tex": "leaves",
        "stone_tex": "cobble",
        "snow_tex": "snow",
        "tree_density": 0.06,
        "flower_density": 0.10,
        "rock_density": 0.05,
        "snow_enabled": False,
        "default_lighting": "forest",
    },
}


def get_biome(name: str) -> dict:
    if name not in BIOMES:
        raise ValueError(f"Unknown biome '{name}'. Valid: {sorted(BIOMES)}")
    return BIOMES[name]
