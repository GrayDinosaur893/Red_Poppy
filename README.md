<div align="center">

<img src="docs/assets/red_poppy_animated_banner.svg" alt="The Little Red Poppy animated voxel banner" width="100%" />

<br />

<img src="docs/assets/cover_the_little_red_poppy.png" alt="The Little Red Poppy — Iron Golem offering a single red poppy from a Baby Villager's point of view" width="100%" />

<br />

<p><strong><em>A World. A Story. An Engine.</em></strong><br />
A Minecraft-inspired cinematic voxel filmmaking pipeline, character animation framework, and self-improving Visual Intelligence Engine built for Blender 5.3.1 (EEVEE) on RTX 4050 6GB.</p>

<p>
  <a href="https://graydinosaur893.github.io/Red_Poppy/"><img src="https://img.shields.io/badge/LIVE_WORLD-Enter_Three.js_Site-e11d48?style=for-the-badge" alt="Enter World" /></a>
  <img src="https://img.shields.io/badge/Blender-5.3.1_EEVEE-161920?style=for-the-badge&logo=blender&logoColor=f97316" alt="Blender 5.3.1" />
  <img src="https://img.shields.io/badge/Python-3.11-161920?style=for-the-badge&logo=python&logoColor=e5e7eb" alt="Python 3.11" />
  <img src="https://img.shields.io/badge/RTX_4050-6GB_VRAM-161920?style=for-the-badge&color=1e293b" alt="RTX 4050 6GB" />
  <img src="https://img.shields.io/badge/Phase_2-PENDING_SCREENSHOTS-7f1d1d?style=for-the-badge" alt="Phase 2 Pending" />
</p>

<p>
  <a href="#-story-beats">Story Beats</a> ·
  <a href="#-engineering-showcase">Engineering</a> ·
  <a href="#-architecture">Architecture</a> ·
  <a href="#-visual-intelligence-engine">Visual Intelligence</a> ·
  <a href="#-quick-start">Quick Start</a> ·
  <a href="#-roadmap">Roadmap</a>
</p>

</div>

---

## Key Highlights

| Pillar | What It Actually Does | Measured Result |
| :--- | :--- | :--- |
| **Box-UV Character Rigs** | Exact Java `EntityModel` proportions with built-in joint pivots (`-Y` forward) | Iron Golem 4/4 source match, 16-angle robustness PASS |
| **Universal Animation** | Character-independent rig adapter + 16+ motion primitives | Tested across `iron_golem`, `baby_villager`, `zombie`, `fox` |
| **Keep-Clear Worlds** | Automatic 2-block clearance corridor along actor paths | 0 stray rocks or trees hiding Baby, Wolf, Fox, or Zombie |
| **BSL-Matched Shaders** | `Closest` pixel textures, bounded `RP_HazeBox`, compositor Glare | **~0.65 s/frame** (`960×540`, `8` samples, Blender `5.3.1`) |
| **Visual Intelligence** | SQLite memory, diff heatmaps, telemetry, Pareto trade-offs, dashboard | `eval-golem`: 3 defects caught → 0 after fix, 17 events kept |

---

## Story Beats

Every frame below is rendered straight from the local **Blender 5.3.1** production pipeline — no stock images, no mockups.

| Morning at Home — Full Family (`S001_SH001`) | Exploring the Village — Professions (`S002_SH002`) |
| :---: | :---: |
| <img src="docs/assets/showcase_village_family.png" width="100%" alt="Village family crossroads" /> | <img src="docs/assets/showcase_professions.png" width="100%" alt="Baby villager walking past librarian, cleric, and blacksmith" /> |
| Grandma (`bread`), Grandpa, Mother, Father, Baby, Cleric, Librarian, Blacksmith | Baby walks forward past Librarian, Cleric, and Blacksmith |

| Wolf &amp; Bone (`S004_SH001`) | Crouch &amp; Sweet Berries (`S004_SH003`) |
| :---: | :---: |
| <img src="docs/assets/showcase_wolf_bone.png" width="100%" alt="Baby offering bone to wolf" /> | <img src="docs/assets/showcase_fox_berries.png" width="100%" alt="Baby crouching with sweet berries as fox approaches" /> |
| Clean `keep_clear` clearing — zero stray rocks, exact ground contact | Fox runs away, then returns as Baby crouches with sweet berries |

| Danger Approaches — Dusk Zombie Chase (`S005_SH002`) | Wolf Defends Baby (`S005_SH003`) |
| :---: | :---: |
| <img src="docs/assets/showcase_zombie_chase.png" width="100%" alt="Baby villager running from zombie at dusk" /> | <img src="docs/assets/showcase_wolf_defense.png" width="100%" alt="Wolf protecting baby villager against zombie beside dropped bone" /> |
| Baby runs forward while Zombie chases — 0 overlapping blocks | Wolf steps in beside dropped bone, lunges, and falls protecting Baby |

---

## Engineering Showcase

### World &amp; Environment Framework (`world/`)
Modular terrain heightmaps (`plains`, `mountain`, `forest_river`, `transition`), snow restricted to mountain peaks, authentic wooden &amp; cobblestone huts with stair roofs, clear glass, crafting tables, and glowing furnaces.

<img src="docs/assets/showcase_world.png" width="100%" alt="World environments sheet" />

### Character Reconstruction (`validation/mc_box_uv.py`)
Exact vanilla box-UV atlas mapping compared against source-derived orthographic and three-quarter views.

<img src="docs/assets/showcase_golem_boxuv.png" width="100%" alt="Iron Golem box-UV comparison" />

| Universal Animation Framework (`animation/`) | Cinematic Camera System (`camera_system/`) |
| :---: | :---: |
| <img src="docs/assets/showcase_animation.png" width="100%" alt="Animation framework contact sheet" /> | <img src="docs/assets/showcase_camera.png" width="100%" alt="8-shot camera showcase sheet" /> |
| `iron_golem`, `baby_villager`, `zombie`, and `fox` poses | Crane, dolly, orbit, tracking, DoF close-up &amp; night poppy ECU |

---

## Architecture

Solid nodes are **implemented and tested**; dashed node is **planned / pending**.

```mermaid
flowchart TD
    REF["Reference Registry - reference/ and intelligence/reference_registry/"]
    WORLD["World and Environment Framework - world/"]
    RIGS["Character Specs and Box-UV Rigs - validation/mc_box_uv.py"]
    ANIM["Universal Animation Framework - animation/"]
    CAM["Cinematic Camera System - camera_system/"]
    RENDER["Blender 5.3.1 EEVEE Renderer - engine/ and render_strip.py"]
    EVAL["Visual Evaluation and Diff Heatmaps - intelligence/evaluation/"]
    PERF["Performance Monitor - psutil and nvidia-smi"]
    DIAG["Defects, Diagnostics and Experiments - intelligence/"]
    MEM["SQLite Memory and Append-Only Events - intelligence.db"]
    DASH["Offline HTML Dashboard and Reports - intelligence/dashboard/"]
    PLAN["Planned: In-Game Validation PENDING_PHASE2 and LPIPS"]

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
```

---

## Visual Intelligence Engine

Built under [`intelligence/`](intelligence/) — turns every render into searchable, reproducible engineering knowledge:

- **Reference Registry &amp; Compatibility Guard:** Blocks invalid comparisons (e.g. `front` ref vs `side` render → `INVALID`).
- **Defect Detection &amp; Diagnostics:** Asset-specific thresholds produce confirmed defect records and deterministic hypotheses (`is_proven=False` until verified).
- **Live Telemetry:** Periodic `psutil` + `nvidia-smi` sampling records real peak RAM, VRAM, GPU%, CPU%, and temperature.
- **Pareto Trade-Offs &amp; Lifecycle:** Compares candidate solutions, completes projects into immutable retrospectives, promotes resolved patterns to global memory, and supports reopening without losing history.

| Before — Procedural (`iter_01_procedural`) | After — Exact Box-UV (`iter_02_box_uv`) |
| :---: | :---: |
| <img src="docs/assets/showcase_intel_iter01.png" width="100%" alt="Iron Golem iter 01 heatmap" /> | <img src="docs/assets/showcase_intel_iter02.png" width="100%" alt="Iron Golem iter 02 heatmap" /> |
| **3 defects** (`edge_sim` 17.91%, `color_sim` 84.49%, `SSIM` 81.84%) | **0 defects** · 17 immutable events preserved across `v1 → v2` |

---

## Quick Start

<details>
<summary><strong>Click to expand commands (Visual Intelligence, Website, Blender Strip Render)</strong></summary>

```powershell
# 1. Run the Visual Intelligence Engine acceptance test & build offline dashboard
python intelligence/cli.py eval-golem
python intelligence/cli.py dashboard

# 2. Preview the Three.js project website locally
python -m http.server 8000 --directory docs

# 3. Render a single shot strip in Blender 5.3.1
blender --background --python production/render_strip.py -- `
  --config production/shot_configs/scene_004.json `
  --shot S004_SH003 --res 960x540 --samples 8 --quality preview --mode preview
```

</details>

<details>
<summary><strong>Repository Structure</strong></summary>

```text
red-poppy/
├── .github/            # Issue/PR templates & GitHub Pages workflow
├── animation/          # Universal core, rig adapter, motions, capability profiles
├── audio/              # Decoupled narration script (narration_script.txt)
├── camera_system/      # Camera rig, timeline, BSL-matched effects
├── docs/               # Three.js GitHub Pages website & curated showcase PNGs
├── engine/             # Blender EEVEE config, shaders, lighting, anim helpers
├── intelligence/       # SQLite memory, evaluator, defects, diagnostics, dashboard
├── production/         # Storyboard, shot configs, strip renderer, QC reports
├── reference/          # Reference docs (extracted Mojang assets stay gitignored)
├── validation/         # Box-UV builder, entity specs, metrics, rig tests
└── world/              # Biomes, terrain, structures, nature, keep_clear composer
```

</details>

---

## Roadmap

- [x] Authentic box-UV rigs (`iron_golem` `v1.1.0`, family/profession villagers, `zombie`, `fox`, `wolf`)
- [x] Universal animation, camera, and `keep_clear` environment frameworks
- [x] Full village cast, wolf + bone, fox crouch + sweet berries, and dusk zombie chase renders
- [x] Visual Intelligence Engine (`intelligence/`) + offline HTML dashboard + Iron Golem acceptance test
- [x] Interactive Three.js project site (`docs/`), `1280×640` social preview, and GitHub Pages workflow
- [ ] Render &amp; QC `S005_SH003` (wolf defending baby) and mux complete preview with narration audio
- [ ] Integrate `world_16chunk.py` horizon into every story shot (with lowered `SNOW_LINE`)
- [ ] Complete **Phase 2** independent vanilla Minecraft screenshot validation (`PENDING_PHASE2`)

---

## Documentation &amp; Hygiene

- [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [GitHub Setup Guide](docs/GITHUB_SETUP.md) · [Storyboard](production/storyboard/STORYBOARD.md) · [Asset Approval Ledger](validation/ASSET_APPROVAL_LEDGER.md)
- Extracted Mojang textures (`reference/vanilla_26.1.1/` and `reference/*_composited.png`) are kept **local-only and gitignored**. Original code &amp; cover artwork by **GrayDinosaur893**. Minecraft is a trademark of Mojang AB.
