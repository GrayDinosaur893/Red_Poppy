# Iron Golem Rigging Foundation Validation Report (`v1.1.0`)

> **Phase 2 Independent Screenshot Validation:** **`PENDING_PHASE2`** (unchanged).

- **Render time (15 frames: 5 poses × 3 views):** `3.21s`
- **UV Audit:** `oob=0`, texel density **`16.0..16.0 px/block`**
- **Offering Forward Check (`-Y`):** neutral Y=`0.000` → offering (`-72°`) Y=`-1.664` (ΔY=`-1.664` blocks) → **`PASS`**

## Built-In Joint Pivot Verification

| Joint | Expected (px) | Actual (px) | Status |
|---|---|---|---|
| `head_pivot` | `[0, -2, 33]` | `[0.0, -2.0, 33.0]` | **PASS** |
| `right_shoulder` | `[-11, 0, 31]` | `[-11.0, 0.0, 31.0]` | **PASS** |
| `left_shoulder` | `[11, 0, 31]` | `[11.0, 0.0, 31.0]` | **PASS** |
| `right_hip` | `[-4.5, 0, 16]` | `[-4.5, 0.0, 16.0]` | **PASS** |
| `left_hip` | `[4.5, 0, 16]` | `[4.5, 0.0, 16.0]` | **PASS** |

## Pose Metrics

| Pose | Right Arm Tip Y (blocks, `-Y`=fwd) | Lowest Z (blocks) | Lowest Z (px) |
|---|---|---|---|
| `neutral` | `0.0` | `0.0` | `0.0` |
| `offering` | `-1.664` | `0.0` | `0.0` |
| `walking` | `0.822` | `0.023` | `0.37` |
| `turning` | `-0.539` | `0.0` | `0.0` |
| `kneeling_prep` | `-1.237` | `-0.101` | `-1.61` |

## Pose Sheet
- `pose_sheet.png` — Rows: `neutral`, `offering`, `walking`, `turning`, `kneeling_prep` | Cols: `front`, `side`, `three_quarter`