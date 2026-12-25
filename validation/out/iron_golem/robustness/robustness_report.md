# Iron Golem Reconstruction Robustness Test (NOT Independent Validation)

> **Scope:** Internal reconstruction integrity check (16-angle turntable, UV/geometry audit, shoulder-pivot pose tests, and lighting tests without material changes). **This is NOT Phase 2 independent in-game screenshot validation.**

- **16-angle turntable render time:** `3.11s` total (`0.19s/frame`)
- **Original material preserved across lighting tests:** `True` (`mat_vanilla_golem_rob`)
- **Programmatic UV/Geometry Audit:** **`ALL PASS`**

## Per-Part UV & Geometry Audit

| Part | Faces | UV Out-of-Bounds | Degenerate UVs | Texel Density (min..max px/block) | Status |
|---|---|---|---|---|---|
| `head` | 6 | 0 | 0 | 16.0..16.0 | **PASS** |
| `nose` | 6 | 0 | 0 | 16.0..16.0 | **PASS** |
| `body` | 6 | 0 | 0 | 16.0..16.0 | **PASS** |
| `waist` | 6 | 0 | 0 | 16.0..16.0 | **PASS** |
| `right_arm` | 6 | 0 | 0 | 16.0..16.0 | **PASS** |
| `left_arm` | 6 | 0 | 0 | 16.0..16.0 | **PASS** |
| `right_leg` | 6 | 0 | 0 | 16.0..16.0 | **PASS** |
| `left_leg` | 6 | 0 | 0 | 16.0..16.0 | **PASS** |

## Visual Sheets
- `turntable_16_sheet.png` — 16 angles (`0°` to `337.5°` in `22.5°` steps)
- `poses_and_lighting_sheet.png` — Top row: `neutral`, `offer (+72° arms)`, `walk swing`; Bottom row: `morning`, `night`, `poppy`

## Known Note
- `mc_box_uv.py` creates arm boxes centered at mid-limb; the pose test wrapped them in shoulder-pivot empties (`z = 31 px`) so arm rotations swing naturally from the shoulder. Add built-in joint pivots to `mc_box_uv.py` before animation.