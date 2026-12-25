# Phase 2 Independent Validation — `iron_golem`

- **Status:** `BLOCKED` (never fabricated)
- **Reason:** Missing real independent vanilla Minecraft 26.1.1 screenshot(s): ['front.png', 'side.png', 'three_quarter.png']
- **Drop Location:** `E:\story-engine-workspace\red-poppy\validation\independent_refs\iron_golem`

## Capture Steps (Vanilla MC 26.1.1, Java 25 Available)
1. Launch clean vanilla Minecraft 26.1.1 (daylight, default textures, NO shaders/resource packs).
2. Spawn an Iron Golem on flat grass/stone.
3. Press F1 to hide HUD, then press F2 for eye-level front.png, side.png, and three_quarter.png.
4. Copy the 3 PNGs into E:\story-engine-workspace\red-poppy\validation\independent_refs\iron_golem and re-run: python validation/phase2_runner.py --asset iron_golem

Once all 3 screenshots exist, re-running this script automatically executes `validate_against_screenshot.py` across all angles and updates `phase2_report.json` / `phase2_report.md`.
