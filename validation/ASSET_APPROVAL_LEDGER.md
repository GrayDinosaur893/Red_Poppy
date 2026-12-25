# Asset Validation & Approval Ledger (`red-poppy`)

Every asset must pass **both** source-derived box-UV verification **and** Phase 2 independent screenshot validation before being marked `APPROVED_FOR_ANIMATION`.

| Asset | Spec File | Source-Derived Box-UV Fidelity | Independent In-Game Validation | Status |
|---|---|---|---|---|
| `iron_golem` | `entity_specs/iron_golem.json` | 100.00% (4/4 angles, `iter_02_box_uv_diff_sheet.png`) | **Awaiting in-game Iron Golem screenshots** (`independent_refs/iron_golem/`) | `PENDING_PHASE2` |
| `baby_villager` | *(Phase 3)* | — | — | `BLOCKED_BY_PHASE2_GATE` |
| `adult_villagers` | *(Phase 3)* | — | — | `BLOCKED_BY_PHASE2_GATE` |
| `zombie` | *(Phase 3)* | — | — | `BLOCKED_BY_PHASE2_GATE` |
| `fox` | *(Phase 3)* | — | — | `BLOCKED_BY_PHASE2_GATE` |
| `wolf` | *(Phase 3)* | — | — | `BLOCKED_BY_PHASE2_GATE` |
| `rabbit` | *(Phase 3)* | — | — | `BLOCKED_BY_PHASE2_GATE` |
| `sheep` | *(Phase 3)* | — | — | `BLOCKED_BY_PHASE2_GATE` |

## Validation Types (strictly separated)
- **Source-Derived Box-UV Fidelity:** Verifies our Blender `mc_box_uv.py` builder maps every pixel of the official extracted Minecraft `26.1.1` texture atlas onto the exact `ModelPart.Cube` geometry across 4 angles.
- **Independent In-Game Similarity:** Compares a Blender render against a real, independently captured vanilla Minecraft screenshot, measuring **geometry, silhouette, texture/SSIM, and lighting separately**.
