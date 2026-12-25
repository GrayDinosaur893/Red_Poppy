# Red Poppy — Lessons Learned, Changelog & Mandatory QC Rules

Mirrors the `RENDER_CHANGELOG.md` + `VISUAL_QC_LOOP.md` discipline from `town-story-engine`.

## Permanent Rules (Check Every Render)
1. **Forward Axis = `-Y` (`yaw` sign rule):**
   - `yaw_deg = 0°` faces `-Y`
   - `yaw_deg = +90°` faces **`+X`** (moving right!)
   - `yaw_deg = -90°` faces **`-X`** (moving left!)
   - Arm forward swing toward `-Y` is **`-X` rotation** (e.g. Iron Golem offering = **`-72°`**; Baby Villager crossed arms = **`-48°`**).
   - *Rule:* Never guess `yaw_deg` — verify moving actors' `(end_x - start_x)` sign matches `yaw_deg`!
2. **Never use infinite `World -> VolumeScatter` in EEVEE 5.3.1:**
   - Absorbs `SUN` light from infinity and turns the entire frame dark.
   - Always use a **bounded `RP_HazeBox` volume cube** (and only in `forest` and `golden_hour`).
3. **Never stretch a 16×16 texture across large surfaces:**
   - Always set `uv_tile=True` (world-unit UVs) or use merged `bmesh` chunks (`world/world_16chunk.py`) so every pixel stays strictly square (`16.0 px/block`).
4. **Never leave empty void behind scenes:**
   - Use panoramic backdrop (`world/backdrop.py` or `world/world_16chunk.py` `512×512` outer skirt + 7 snowy mountain peaks + forest treeline).
   - Skip the flat grass skirt on carved river scenes (`forest_river`) so the blue river isn't buried.
5. **Ground contact on uneven terrain:**
   - On non-flat terrains (`forest_river`, `mountain`, `transition`), query `terrain.height_at(x, y)` instead of hardcoding `z = 0.0`.
6. **Vanilla `26.1.1` entity texture layers:**
   - `villager_baby.png` lacks robe opacity on its own — composite `villager.png` + `type/plains.png` (or `type/snow.png` winter sweater).
7. **Always close pitched roof gable ends:**
   - Fill front/back wooden gable triangles (`world/structures.py`) and use real L-shaped cobblestone stairs + clear alpha-cutout `glass.png` + real wooden doors.
8. **Audio sample-rate check before pitch shift:**
   - `In-This-Town-Voice-Model` outputs **`44100 Hz` MP3** — always match `asetrate=44100*1.08,aresample=44100,atempo=1/1.08` (never `24000`).
9. **No duplicate background Blender jobs:**
   - Kill superseded render tasks before launching a new one so RTX 4050 6GB VRAM isn't split.

## Bug & Fix Changelog
| Issue | Cause | Fix |
|---|---|---|
| Right half of shader compare pitch black | Infinite `World -> VolumeScatter` absorbed `SUN` | Bounded `RP_HazeBox` volume cube in `engine/shaders.py` |
| Confetti/noisy procedural blocks | Random per-pixel colors | Switched to official local vanilla `26.1.1` block textures (`world/vanilla_mats.py`) |
| Baby villager arms behind back | `arms_pivot` X rotation `+48°` | Fixed to **`-48°`** |
| Iron Golem offering arms swung backward | `+72°` X rotation swung toward `+Y` | Fixed to **`-72°`** (`-Y` forward) |
| Stale `sit` hips in `idle` pose | `apply_pose` didn't reset joints | Added full mapped-joint rest reset inside `UniversalRigAdapter.apply_pose` |
| Hollow roof gables / fake yellow windows | Missing gable walls / emissive slabs | Added filled gables, L-stairs, clear `glass.png`, real oak/spruce doors |
| Baby villager & zombie walking backwards (`S002`, `S005`, `S006`, `S007`) | Inverted `yaw_deg` sign (`±90°`) | Fixed all shot configs to `+90°` (`+X`) and `-90°` (`-X`) |
| `17th Breakup` voiceover stretched to `113.8s` | `asetrate=24000` on `44100 Hz` MP3 | Re-ran with `44100 Hz` → exact `61.9s` |
