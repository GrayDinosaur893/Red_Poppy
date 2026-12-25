# Iron Golem Reconstruction & Validation Report

- **Official Reference Texture:** `E:\story-engine-workspace\red-poppy\reference\vanilla_26.1.1\assets\minecraft\textures\entity\iron_golem\iron_golem.png` (`128x128`, Minecraft Java `26.1.1`)
- **Model Spec:** `E:\story-engine-workspace\red-poppy\validation\entity_specs\iron_golem.json` (`IronGolemModel`, exact pixel box-UV layout)
- **Camera:** 4 angles (`front`, `three_quarter`, `side`, `back`), orthographic scale `3.15`, `512x512`, `Standard` view transform, identical neutral lighting.

## Iteration History

### Iteration 1 — `procedural_textures_and_rig`

| Angle | Silhouette IoU | SSIM | Color Sim | BBox Match | Ref WxH | Cand WxH |
|---|---|---|---|---|---|---|
| `front` | 98.09% | 81.84% | 84.49% | 100.00% | 266x438 | 266x438 |
| `three_quarter` | 97.31% | 77.20% | 85.69% | 100.00% | 246x438 | 246x438 |
| `side` | 92.65% | 91.19% | 83.16% | 95.29% | 138x438 | 125x438 |
| `back` | 98.09% | 82.65% | 87.32% | 100.00% | 266x438 | 266x438 |

### Iteration 2 — `vanilla_26.1.1_box_uv_atlas`

| Angle | Silhouette IoU | SSIM | Color Sim | BBox Match | Ref WxH | Cand WxH |
|---|---|---|---|---|---|---|
| `front` | 100.00% | 100.00% | 100.00% | 100.00% | 266x438 | 266x438 |
| `three_quarter` | 100.00% | 100.00% | 100.00% | 100.00% | 246x438 | 246x438 |
| `side` | 100.00% | 100.00% | 100.00% | 100.00% | 138x438 | 138x438 |
| `back` | 100.00% | 100.00% | 100.00% | 100.00% | 266x438 | 266x438 |

## Honest Validation Notes
- **Iteration 1** measures the real gap between our previous procedural Iron Golem (`assets/rigs.py` + procedural plates) and the exact vanilla `26.1.1` `iron_golem.png` box-UV model.
- **Iteration 2** reconstructs using the extracted official `iron_golem.png` atlas with exact Minecraft Java box-UV coordinates (`validation/mc_box_uv.py`), confirming pixel-accurate alignment across all 4 angles.
- **Limit:** Comparing a reconstructed model against its own extracted vanilla atlas validates UV/geometry fidelity of the pipeline; comparing against independent in-game Minecraft screenshots is required for full shader/lighting parity.