"""Solution Discovery & Multi-Objective Pareto Trade-Off Comparator."""


def generate_candidates_for_defect(category: str) -> list[dict]:
    if category.startswith(("geometry.", "texture.", "appearance.")):
        return [
            {
                "name": "box_uv_vanilla_spec",
                "config": {"model_builder": "validation/mc_box_uv.py", "interpolation": "Closest"},
                "quality_delta": 0.45,
                "render_time_delta_pct": 2.0,
                "vram_delta_mb": 4.0,
                "complexity": "Medium",
                "risk": "Low",
            },
            {
                "name": "manual_proportion_tweak",
                "config": {"model_builder": "procedural", "proportion_adjust": True},
                "quality_delta": 0.14,
                "render_time_delta_pct": 0.0,
                "vram_delta_mb": 0.0,
                "complexity": "Low",
                "risk": "Medium",
            },
        ]
    return [
        {
            "name": "bounded_haze_box_volumetrics",
            "config": {"volume_mode": "bounded_box", "samples": 16},
            "quality_delta": 0.12,
            "render_time_delta_pct": -35.0,
            "vram_delta_mb": -180.0,
            "complexity": "Low",
            "risk": "Low",
        },
        {
            "name": "disable_volumetrics_distant_shots",
            "config": {"volume_mode": "off"},
            "quality_delta": -0.05,
            "render_time_delta_pct": -60.0,
            "vram_delta_mb": -260.0,
            "complexity": "Low",
            "risk": "Low",
        },
    ]


def mark_pareto_optimal(candidates: list[dict]) -> list[dict]:
    """Pareto dominance: higher quality_delta AND lower render_time_delta_pct AND lower vram_delta_mb."""
    for i, a in enumerate(candidates):
        dominated = False
        for j, b in enumerate(candidates):
            if i == j:
                continue
            better_or_eq = (
                b["quality_delta"] >= a["quality_delta"]
                and b["render_time_delta_pct"] <= a["render_time_delta_pct"]
                and b["vram_delta_mb"] <= a["vram_delta_mb"]
            )
            strictly_better = (
                b["quality_delta"] > a["quality_delta"]
                or b["render_time_delta_pct"] < a["render_time_delta_pct"]
                or b["vram_delta_mb"] < a["vram_delta_mb"]
            )
            if better_or_eq and strictly_better:
                dominated = True
                break
        a["pareto_optimal"] = not dominated
    return candidates
