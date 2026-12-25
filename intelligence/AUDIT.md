# Phase 0 — Red Poppy Repository & Hardware Audit

**Audited Workspace:** `E:\story-engine-workspace\red-poppy`
**Date:** 2026-12-25

## 1. Hardware & Runtime Dependencies
| Component | Status | Measured Detail |
|---|---|---|
| Python | OK | `3.11.9` (64-bit Windows) |
| GPU | OK | `NVIDIA GeForce RTX 4050 Laptop GPU` (`6141 MiB` VRAM, `nvidia-smi` active) |
| Blender | OK | `5.3.1` (`BLENDER_EEVEE`, compositor Glare, node-based AO) |
| `numpy` / `PIL` / `cv2` / `scipy` / `psutil` / `sqlite3` | OK | Installed and verified |
| `skimage` | MISSING | Not required; reusing existing `validation/metrics.py` + `cv2` |

## 2. Existing Working Modules (REUSED — Not Rewritten)
| Existing Module | Responsibility | Mapped Intelligence Layer |
|---|---|---|
| `engine/render.py`, `engine/shaders.py`, `engine/lighting.py`, `engine/camera.py`, `engine/anim.py` | Blender EEVEE rendering, BSL-matched shaders, deterministic animation | Render Orchestration & Performance target |
| `validation/metrics.py` | Honest `silhouette_iou`, `ssim_score`, `color_similarity`, `bbox_metrics`, diff heatmaps | `intelligence/evaluation/` (reused directly!) |
| `validation/mc_box_uv.py`, `validation/entity_specs/*.json` | Exact Java box-UV models with built-in joint pivots | Reference & Geometry specs |
| `validation/out/iron_golem/` | Real `ref/`, `iter_01_procedural/`, `iter_02_box_uv/` renders | First real end-to-end acceptance test |
| `reference/vanilla_26.1.1/` | Read-only extracted vanilla Minecraft `26.1.1` textures | `intelligence/reference_registry/` |
| `animation/`, `world/`, `camera_system/`, `production/` | Universal rigs, biomes/terrain/structures, camera rig, strip renderer | Production monitoring & `keep_clear` QC |

## 3. Identified Gaps Addressed by `intelligence/`
1. No persistent SQLite database or append-only event stream across renders/projects.
2. No centralized reference registry with compatibility checks (angle, pose, lighting, resolution).
3. No multi-dimension evaluator combining geometry, texture sharpness, lighting exposure, framing, and temporal flicker.
4. No persistent defect records with configurable asset-specific thresholds and resolution history.
5. No deterministic root-cause hypothesis engine separating facts from hypotheses.
6. No periodic background RAM/VRAM/GPU/CPU telemetry sampler (`nvidia-smi` + `psutil`).
7. No Pareto/trade-off candidate solution comparator or isolated experiment tracker.
8. No explicit project lifecycle (`PLANNED -> ACTIVE -> REVIEW_PENDING -> ANALYZING -> COMPLETED` + reopen).
9. No offline visual HTML dashboard built strictly from recorded SQLite data.
