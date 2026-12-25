<div align="center">

<img src="docs/assets/cover_the_little_red_poppy.png" alt="The Little Red Poppy — Iron Golem offering a single red poppy from a Baby Villager's point of view" width="100%" />

<br />
<br />

# THE LITTLE RED POPPY

*A Minecraft-inspired cinematic storytelling and visual intelligence project.*

<br />

[![Blender 5.3.1](https://img.shields.io/badge/Blender-5.3.1_EEVEE-161920?style=flat-square&logo=blender&logoColor=e11d48)](https://www.blender.org/)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-161920?style=flat-square&logo=python&logoColor=e5e7eb)](https://www.python.org/)
[![Target GPU](https://img.shields.io/badge/Target_GPU-RTX_4050_6GB-161920?style=flat-square&color=1f2430)](https://www.nvidia.com/)
[![Phase 2 Validation](https://img.shields.io/badge/Phase_2_Screenshots-PENDING-161920?style=flat-square&color=7f1d1d)](validation/ASSET_APPROVAL_LEDGER.md)

<br />

[Overview](#2-project-overview) · [Showcase](#3-cinematic-showcase) · [Architecture](#5-architecture) · [Visual Intelligence](#9-visual-intelligence-engine) · [Usage](#12-installation-and-usage) · [Roadmap](#14-roadmap)

</div>

---

## 2. Project Overview

**The Little Red Poppy** is a Blender-based voxel filmmaking engine and visual-engineering pipeline created to tell a quiet, emotional slice-of-life story from a **Baby Villager's** perspective: a peaceful village nestled between green plains and snowy mountain peaks, a wandering trip into the forest, gentle encounters with a wolf and a shy fox, a dark turn at dusk, and the village Iron Golem (*"Clank"*) standing watch and offering a single red poppy.

Beyond the animated film itself, this repository houses a reusable **character, animation, world, camera, and visual intelligence stack** designed for an RTX 4050 6GB GPU: every frame is a deterministic function of time `t`, authentic proportions and `Closest`-interpolated pixel textures are preserved, and every claim is backed by real saved renders and measurements.

---

## 3. Cinematic Showcase

### World & Environment
Modular terrain heightmaps, biome rules (snow restricted to high peaks), vanilla-proportioned village houses, forest clearings, riverbanks, and village-to-forest transitions.

![World Environments Sheet](docs/assets/showcase_world.png)

### Full Village Cast & Story Beats
Morning at home with Grandma (`bread`), Grandpa, Mother, Father, Baby Villager, Cleric, Librarian, and Blacksmith — plus the forest clearing sequence where the crouching Baby Villager offers sweet berries to a shy fox.

| Full Village Family (`S001_SH001`) | Baby Crouching + Sweet Berries + Fox (`S004_SH003`) |
| :---: | :---: |
| ![Village Family](docs/assets/showcase_village_family.png) | ![Fox and Sweet Berries](docs/assets/showcase_fox_berries.png) |

### Character Reconstruction (`Iron Golem` Box-UV)
Java `EntityModel` box-UV reconstruction compared against source-derived views with difference maps across four angles.

![Iron Golem Box-UV Comparison](docs/assets/showcase_golem_boxuv.png)

### Universal Rigging & Animation Framework
Character-independent pose evaluation across `iron_golem`, `baby_villager`, `zombie`, and quadruped (`fox`) rigs.

![Universal Animation Framework Sheet](docs/assets/showcase_animation.png)

### Cinematic Camera System
Eight-shot camera rig showcase covering establishing, crane reveal, dolly in, orbit, tracking, close-up depth of field, and extreme close-up night poppy lighting.

![Camera Showcase Sheet](docs/assets/showcase_camera.png)

---

## 4. Core Features

- **Deterministic Voxel Animation:** Every frame is driven by explicit time `t` and seeded randomness with no hidden simulation state.
- **Authentic Box-UV Character Rigs:** Built-in joint pivots (`head`, `shoulder`, `hip`, `tail`, `leg`) preserving exact vanilla atlas coordinates and `-Y` forward facing.
- **Reusable Motion Library:** 16+ configurable motion primitives (`idle`, `walk`, `run`, `jump`, `turn`, `head_tilt`, `offer`, `crouch`, `sit`, `lie_down`, quadruped locomotion).
- **Actor Keep-Clear World Composer:** Automatic 2-block corridor clearance (`keep_clear`) prevents random rocks or trees from overlapping or hiding characters along their paths.
- **BSL-Matched EEVEE Shader Pass:** Crisp `Closest` texture interpolation, soft shadows, node-based AO, bounded volumetric haze (`RP_HazeBox`), compositor Glare, animated water ripples, and close-up-only DoF — zero motion blur.
- **Visual Intelligence Engine:** Persistent SQLite database, reference registry with compatibility guard, defect tracking, root-cause hypotheses, live `psutil` + `nvidia-smi` telemetry, Pareto trade-off comparisons, project lifecycle retrospective, and offline HTML dashboard.

---

## 5. Architecture

Only currently implemented systems are drawn as solid boxes; planned extensions are clearly labelled.

```mermaid
flowchart TD
    REF["Reference Registry\n(reference/, intelligence/reference_registry/)"]
    WORLD["World & Environment Framework\n(world/: terrain, biomes, structures, nature, keep_clear)"]
    RIGS["Character Specs & Box-UV Rigs\n(validation/mc_box_uv.py, entity_specs/)"]
    ANIM["Universal Animation Framework\n(animation/: core, adapter, motions, profiles)"]
    CAM["Cinematic Camera System\n(camera_system/: rig, timeline, effects)"]
    RENDER["Blender 5.3.1 EEVEE Renderer\n(engine/ + production/render_strip.py)"]
    EVAL["Visual Evaluation & Diff Heatmaps\n(validation/metrics.py + intelligence/evaluation/)"]
    PERF["Performance Monitor\n(psutil + nvidia-smi)"]
    DIAG["Defects, Diagnostics & Experiments\n(defects/, diagnostics/, solutions/, experiments/)"]
    MEM["SQLite Memory & Append-Only Events\n(intelligence/data/intelligence.db, events.jsonl)"]
    DASH["Offline HTML Dashboard & Reports\n(intelligence/dashboard/, reporting/)"]
    PLAN["Planned: Independent In-Game Screenshot\nValidation (PENDING_PHASE2) & LPIPS"]

    REF --> RIGS
    WORLD --> RENDER
    RIGS --> ANIM
    ANIM --> RENDER
    CAM --> RENDER
    RENDER --> EVAL
    RENDER --> PERF
    REF --> EVAL
    EVAL --> DIAG
    PERF --> MEM
    DIAG --> MEM
    MEM --> DASH
    EVAL -.-> PLAN

    classDef planned stroke-dasharray: 5 5,stroke:#e11d48,fill:#1b1216,color:#fda4af;
    class PLAN planned;
```

---

## 6. Character and Animation System

| Entity Spec | Rig Type | Status |
| --- | --- | --- |
| `iron_golem.json` (`v1.1.0`) | `golem` | Box-UV 4/4 source match, 16-angle robustness PASS, 5-pose rig PASS (`PENDING_PHASE2` in-game screenshots) |
| `baby_villager.json` | `villager` | Active in production strips (crossed arms, crouch, offer) |
| `adult_villager.json` | `villager` | Active (`grandma`, `grandpa`, `mother`, `father`, `librarian`, `cleric`, `blacksmith`, `snow`) |
| `zombie.json` | `biped` | Active in production strips |
| `fox.json` | `quadruped` | Active (idle, walk, run, sit) |
| `wolf.json` | `quadruped` | Active (walk, sit) |

All rigs use `-Y` forward facing (`+90°` faces `+X`, `-90°` faces `-X`), so walking motions align with travel direction.

---

## 7. World and Environment

- **Terrain Profiles (`world/terrain.py`):** Deterministic seeded heightmaps (`plains`, `mountain`, `forest_river`, `transition`).
- **Biomes (`world/biomes.py`):** Snow restricted to mountain peaks above configured `snow_line`.
- **Structures (`world/structures.py`):** Modular wooden and cobblestone village houses with L-shaped stair roofs, recessed doors, clear glass panes, filled gables, crafting tables, furnaces, and warm interior lighting.
- **Nature & Clearance (`world/nature.py`, `world/composer.py`):** Deterministic oak trees, poppies, and rocks respecting the automatic `keep_clear` actor path corridor.
- **Large Horizon (`world/world_16chunk.py`):** Optimized merged-mesh `512×512` horizon world validated separately (`build=0.55s`, ~`576 MiB` VRAM); not yet integrated into every story strip.

---

## 8. Rendering Pipeline

- **Engine:** Blender `5.3.1` (`BLENDER_EEVEE`), hardware target RTX 4050 6GB VRAM.
- **Preview Standard:** `960×540`, `24 FPS`, H.264 (`yuv420p`), `8–12` samples.
- **Final Standard:** `1920×1080`, `24 FPS`, H.264 (`yuv420p`).
- **Individual Strips:** Rendered per shot via `production/render_strip.py` with automatic 4-frame QC strips (`production/reports/<SHOT>_qc.png`).
- **Narration Audio:** Kept decoupled from visual rendering (`audio/narration_script.txt` and `audio/narration_itt.mp3` generated externally).

---

## 9. Visual Intelligence Engine

Implemented under `intelligence/` as a lightweight, self-improving QA and engineering layer:

| Capability | Status | Module |
| --- | --- | --- |
| SQLite database + append-only `events.jsonl` | **Implemented & Tested** | `intelligence/memory/db.py` |
| Reference registry & compatibility guard | **Implemented & Tested** | `intelligence/reference_registry/registry.py` |
| Multi-dimension evaluation & diff heatmaps | **Implemented & Tested** | `intelligence/evaluation/evaluator.py` |
| Asset-specific defect detection & thresholds | **Implemented & Tested** | `intelligence/defects/detector.py` |
| Root-cause hypothesis engine (`is_proven=False`) | **Implemented & Tested** | `intelligence/diagnostics/analyzer.py` |
| Live `psutil` + `nvidia-smi` telemetry sampler | **Implemented & Tested** | `intelligence/performance/monitor.py` |
| Pareto trade-off & experiment recorder | **Implemented & Tested** | `intelligence/solutions/tradeoff.py`, `experiments/runner.py` |
| Project lifecycle (`ACTIVE -> COMPLETED` + reopen) | **Implemented & Tested** | `intelligence/project_lifecycle/lifecycle.py` |
| Offline HTML dashboard & Markdown/JSON reports | **Implemented & Tested** | `intelligence/dashboard/generator.py`, `reporting/reports.py` |
| Temporal frame-to-frame flicker detector | **Planned** | — |
| LPIPS / `skimage` perceptual similarity | **Planned** | — |
| Independent vanilla in-game screenshot validation | **PENDING_PHASE2** | `validation/independent_refs/` |

### Real Iron Golem Comparison Evidence (`eval-golem`)

| Before — Procedural (`iter_01_procedural`) | After — Exact Box-UV (`iter_02_box_uv`) |
| :---: | :---: |
| ![Iron Golem Iter 01 Comparison](docs/assets/showcase_intel_iter01.png) | ![Iron Golem Iter 02 Comparison](docs/assets/showcase_intel_iter02.png) |

Measured from the actual `eval-golem` run (`proj_ed76e37745`):
- `iter_01_procedural`: **3 confirmed defects** (`geometry.edge_sim` `17.91%`, `texture.color_sim` `84.49%`, `appearance.ssim` `81.84%`).
- `iter_02_box_uv`: **0 defects**, all 3 earlier defects resolved with full immutable history preserved.
- Compatibility guard: comparing a `front` reference to a `side` render is blocked as `INVALID`.
- Lifecycle: project completed (`v1`), retrospective written, 3 patterns promoted to `global_knowledge`, reopened as `v2` with **17 immutable events preserved**.

---

## 10. Performance and Optimization

- Designed for **RTX 4050 Laptop GPU (6141 MiB VRAM)**.
- Bounded `RP_HazeBox` volume cube avoids infinite-world light absorption and heavy volumetric overhead.
- Linked mesh instancing for terrain blocks and foliage keeps memory footprint low.
- Default single GPU render process to avoid VRAM contention.
- Measured CPU-free preview strip render speed: **~0.65 sec/frame** at `960×540`, `8` samples (Blender `5.3.1`).

---

## 11. Validation and Testing

- Source-derived box-UV reconstruction: `validation/out/iron_golem/` (`ref/`, `iter_01_procedural/`, `iter_02_box_uv/`).
- Rig validation: `validation/validate_golem_rig.py` (neutral, offering `-72°`, walking, turning, kneeling prep).
- Visual Intelligence end-to-end test: `python intelligence/cli.py eval-golem`.
- **Honest status:** Phase 2 independent vanilla Minecraft screenshot validation remains **`PENDING_PHASE2`** (automated MC `26.1.1` launch requires Java 25; local environment has OpenJDK 21).

---

## 12. Installation and Usage

### Prerequisites
- Windows (PowerShell 5.1)
- Blender `5.3.1`
- Python `3.11+` (`numpy`, `pillow`, `opencv-python`, `psutil`, `scipy`)
- `ffmpeg` on `PATH`

### Visual Intelligence Engine
```powershell
python intelligence/cli.py init
python intelligence/cli.py eval-golem
python intelligence/cli.py dashboard
```
Open `intelligence/data/dashboard.html` in any browser (100% offline).

### Render a Production Shot Strip
```powershell
blender --background --python production/render_strip.py -- `
  --config production/shot_configs/scene_004.json `
  --shot S004_SH003 `
  --res 960x540 --samples 8 --quality preview --mode preview
```

---

## 13. Repository Structure

```text
red-poppy/
├── animation/          # Universal animation core, rig adapter, motion library, profiles
├── assets/             # Legacy/base rig helpers and original procedural textures
├── audio/              # Decoupled narration script (narration_script.txt)
├── camera_system/      # Reusable camera rig, timeline, and cinematic effects
├── docs/assets/        # Curated README cover art and showcase images
├── engine/             # Blender render config, shaders, lighting, deterministic anim helpers
├── intelligence/       # Visual Intelligence Engine (SQLite, eval, defects, perf, dashboard)
├── production/         # Storyboard, shot configs, strip renderer, QC reports
├── reference/          # Reference guides (local extracted Mojang assets are gitignored)
├── validation/         # Box-UV builder, entity specs, metrics, robustness & rig tests
├── world/              # Terrain, biomes, structures, nature, keep_clear composer, 16-chunk world
└── README.md
```

---

## 14. Roadmap

- [x] Authentic box-UV character reconstruction (`iron_golem` `v1.1.0`, villagers, `zombie`, `fox`, `wolf`)
- [x] Universal animation, environment (`keep_clear`), and cinematic camera frameworks
- [x] Full village family, mountain sweater villagers, wolf + bone, and fox crouch + sweet berries scenes
- [x] Visual Intelligence Engine (`intelligence/`) + offline HTML dashboard + Iron Golem acceptance test
- [ ] Finish re-rendering remaining updated strips with `keep_clear` and mux final narration preview
- [ ] Integrate `world_16chunk.py` horizon into every story shot (with lowered `SNOW_LINE`)
- [ ] Add temporal frame-to-frame flicker detection and optional LPIPS metric
- [ ] Complete **Phase 2** independent in-game Minecraft screenshot validation (`PENDING_PHASE2`)

---

## 15. Contributing and License

- Keep extracted Minecraft game assets (`reference/vanilla_26.1.1/` and derived composited PNGs) **local and gitignored** — never commit Mojang assets.
- Do not overwrite approved specs, validation history, or baseline configurations without recording a versioned change.
- Original project code and documentation belong to the repository author (`GrayDinosaur893`). Minecraft is a trademark of Mojang AB; no official Mojang affiliation is implied.
