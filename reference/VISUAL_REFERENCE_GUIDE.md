# Vanilla Minecraft Visual Reference Guide — `THE LITTLE RED POPPY`

> **Ground Truth Source:** Local Minecraft Java `26.1.1` (`C:\Users\DIVYANSH\AppData\Roaming\.minecraft\versions\26.1.1\26.1.1.jar`, pack format `84.0`).  
> **Rule:** Original game files remain untouched. Extracted assets live in `reference/vanilla_26.1.1/` for **local read-only reference only**. See `ASSET_INVENTORY.md` for the full 503-file list and `reference_sheet.png` for the visual overview.

---

## 1. Core Scale & Voxel Geometry Rules
- **1 full block = 1.0 Blender unit = 16 × 16 texels** (`1 px = 1/16 = 0.0625` units).
- **Texture filtering:** Always `Closest` (nearest-neighbor). Never blur, soften, or upscale with linear interpolation.
- **Color management:** `Standard` view transform (preserves authentic vanilla hue/contrast without filmic washout).
- **World-unit UVs:** Box faces must map UVs proportional to world dimensions so every pixel stays strictly square (`16 px/block`).
- **Alpha-cutout cross-plants:** Flowers (`poppy`, `dandelion`), mushrooms (`red_mushroom`, `brown_mushroom`), grass tufts, and `torch` use **crossed transparent 16×16 planes** (X-shape), NOT solid 3D boxes.

## 2. Greyscale Biome Tinting (Critical Vanilla Rule)
Several extracted vanilla block textures are intentionally **greyscale** and tinted by biome colormaps:
- `grass_block_top.png` → multiplied by `colormap/grass.png` (e.g., Plains ~`#91BD59`, Forest ~`#79C05A`, Snowy ~`#80B497`).
- `oak_leaves.png` → multiplied by `colormap/foliage.png` (Plains ~`#77AB2F`, Forest ~`#59AE30`).
- `spruce_leaves.png` → fixed cool spruce tint (~`#619961`).
- `water_still.png` → translucent water tint (Plains ~`#3F76E4`, cool forest ~`#3D6BA6`).
- `grass_block_side.png` → has dirt + grass overhang pre-baked; `grass_block_side_overlay.png` is tinted separately by biome grass color.

## 3. Character & Mob Proportions (in blocks / pixels, 16 px = 1 block)
| Entity | Height (blocks) | Texture Sheet | Visual Identity Rules |
|---|---|---|---|
| **Adult Villager** | `1.95` (~31 px) | `villager.png` (64×64) | Head `8×10×8` px, prominent nose `2×4×2`, crossed-arm folded robe, tall body `8×12×6`, coat layer `8×18×6`. |
| **Baby Villager** | `~0.98` (half height, oversized head!) | `villager_baby.png` | Uses dedicated baby villager proportions in `26.1.1`; big expressive head, short robe, gentle eyes. |
| **Lower Plains Villager** | `1.95` | `type/plains.png` | Warm brown everyday tunic & trousers (no winter coat). |
| **Mountain Snowy Villager** | `1.95` | `type/snow.png` | Teal winter sweater/parka with cream fur hood & hem trim! |
| **Librarian / Cleric / Blacksmith** | `1.95` | `profession/{librarian,cleric,weaponsmith}.png` | Librarian: red/gold book hat + white apron. Cleric: purple robe with gold trim. Blacksmith: leather apron + dark visor/eyepatch. |
| **Iron Golem** | `2.70` (~43 px) | `iron_golem.png` (128×128) | Head `8×10×8` + nose `2×4×2`, broad chest `18×12×11`, narrow waist `9×5×6`, massive long arms `4×30×6`, legs `6×16×5`. Cream-grey iron plates with **delicate climbing green vines** down torso & arms (NOT solid green legs!). Glowing red eyes. |
| **Zombie** | `1.95` | `zombie.png` (64×64) | Classic player proportions (`8×8×8` head, `8×12×4` torso, `4×12×4` limbs), arms extended straight forward (+90°), sage-green skin, cyan/teal shirt, indigo pants. |
| **Fox** | `0.70` | `fox.png` (48×32) | Low sleek body, pointed ears, snout, fluffy white-tipped tail. |
| **Wolf** | `0.85` | `wolf.png` (64×32) | Distinct ruff/neck fur block, snout, upright ears, straight tail. |
| **Rabbit** | `0.50` | `rabbit/white.png` (64×32) | Small fluffy hopper with tall upright ears and tiny front paws. |
| **Sheep** | `1.30` | `sheep.png` (64×32) | Inner tan body + outer thick wool jacket (`sheep_fur.png`). |

## 4. Architecture & Environment Palette Rules
- **Lower Village Houses:** `oak_planks`, `oak_log` corner pillars, `cobblestone` foundations/roofs, `glass` panes, `oak_door`, `wheat_stage0..7` farms with `farmland` & `hay_block`, `dirt_path` walkways, `torch` / `lantern` warm accents.
- **Mountain Houses:** `spruce_planks`, `spruce_log`, `cobblestone`, `snow` resting on roofs and high peaks ONLY (plains remain lush green!).
- **Forest:** Tall `oak_log` & `spruce_log` canopies, `oak_leaves` / `spruce_leaves` dappled sunlight, `poppy`, `dandelion`, `red_mushroom`, `brown_mushroom`, winding `water_still` / `water_flow` stream.

## 5. Vanilla Lighting, Fog, Sky & Particles
- **Sun & Moon:** Square celestial sprites (`celestial/sun.png`, `celestial/moon/full_moon.png`).
- **Clouds:** Flat blocky white translucent sheet (`environment/clouds.png`) drifting slowly along one axis.
- **Particles (16×16/8×8 sprites):** `flame`, `big_smoke_0..11`, `angry`, `heart`, `happy`, `snowflake`, `splash_0..3`.
- **Lighting progression for `THE LITTLE RED POPPY`:**
  1. Morning: crisp warm daylight, blue sky gradient, soft clouds.
  2. Forest: dappled sunlight through leaves + subtle bounded volumetric shafts.
  3. Dusk: amber-coral horizon shifting to slate twilight.
  4. Night: deep cool indigo sky, crisp stars, readable moon rim light.
  5. Poppy moment: cool night contrast + **one small warm red-amber glow** centered on the red poppy.
- **Custom Shader Rule:** Shaders (`engine/shaders.py`) enhance atmosphere, AO, water ripples, wind sway, and gentle Glare — they must **never** blur pixels, replace Minecraft palettes, or turn blocks shiny/plastic.

## 6. Next Step (Pending User Decision)
Before updating `red-poppy/assets/` rigs and textures to match this exact vanilla ground truth:
1. Review `reference_sheet.png`, `ASSET_INVENTORY.md`, and this guide.
2. Confirm whether future scenes should:
   - **Option A:** Generate **clean original look-alike textures** guided closely by these vanilla palettes, proportions, and crossed-plane rules (keeps the repo 100% copyright-clean), OR
   - **Option B:** Drive local personal renders directly from the **extracted `vanilla_26.1.1` textures** (local-only, never redistributed).
3. Send the **3–4 narration lines** for the vertical slice (Scenes 7–8) so we can build `timeline.json` and animate the slice.
