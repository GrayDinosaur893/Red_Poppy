# Changelog

All notable milestones in **The Little Red Poppy** are documented here. Only verified work is listed.

## [Unreleased]
- `S005_SH003`: Wolf protecting Baby Villager scene added to `production/shot_configs/scene_005.json` (queued for render).
- Full re-render of updated strips with automatic `keep_clear` corridor and narration mux (`audio/narration_itt.mp3`).
- Phase 2 independent vanilla Minecraft screenshot validation (`PENDING_PHASE2`).

## [0.5.0] — 2026-12-25
### Added
- **GitHub Pages Voxel World Website (`docs/`):** Interactive Three.js WebGL entry world with 7 location hubs (Village, Character Workshop, Animation Academy, Cinematic Studio, Redstone Laboratory, World Map, Archive/Timeline) plus graceful WebGL fallback.
- **Repository Presentation:** Original 16:9 Baby Villager POV cover art, `1280x640` GitHub social preview, `CONTRIBUTING.md`, issue/PR templates, and GitHub Pages workflow.
- **Visual Intelligence Engine (`intelligence/`):** SQLite DB, append-only `events.jsonl`, reference registry & compatibility guard, multi-dimension evaluator + diff heatmaps, configurable defect detector, deterministic root-cause hypotheses, live `psutil` + `nvidia-smi` telemetry sampler, Pareto trade-off tracker, project lifecycle (`ACTIVE -> COMPLETED` + reopen), and offline HTML dashboard.
- **Real Acceptance Test (`eval-golem`):** Detected 3 confirmed defects on `iter_01_procedural`, 0 on `iter_02_box_uv`, blocked mismatched view angle as `INVALID`, completed project `v1`, and reopened as `v2` preserving 17 events.

## [0.4.0] — 2026-12-25
### Added
- **Automatic `keep_clear` Corridor:** `world/composer.py` and `production/render_strip.py` reserve a 2-block radius along actor paths so random rocks/trees never overlap or hide characters.
- **Full Village Family & Wildlife:** Added `adult_villager.json`, `wolf.json`, 9 animation profiles, and vanilla item props (`bread`, `bone`, `sweet_berries`).
- **Decoupled Narration:** Added `audio/narration_script.txt` matching the 9-scene sequence.

## [0.3.0] — 2026-12-24
### Added
- Phase 3 Universal Animation Framework (`animation/`).
- Phase 4 Universal Environment & World Framework (`world/`), including `world_16chunk.py` prototype (`512x512` horizon skirt).
- Phase 5 Universal Cinematic Camera Framework (`camera_system/`).
- Phase 6 strip production pipeline (`production/render_strip.py`) and 9-scene storyboard.

## [0.2.0] — 2026-12-23
### Added
- Exact Java box-UV reconstruction (`validation/mc_box_uv.py`) for `iron_golem` (`v1.1.0`) with built-in joint pivots (`-72°` forward offering).
- 16-angle robustness test and 5-pose rig validation.
