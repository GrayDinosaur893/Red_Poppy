# Independent In-Game Screenshot References — Iron Golem (Phase 2)

Drop independently captured vanilla Minecraft `26.1.1` screenshots of an **Iron Golem** here:

- `front.png` — eye-level front view, flat grass/stone ground, daylight, **no shaders**, press `F1` to hide HUD before `F2`
- `side.png` — eye-level side profile
- `three_quarter.png` — 3/4 view

*(Optional binary masks: `front_mask.png`, `side_mask.png`, `three_quarter_mask.png` for exact Silhouette IoU.)*

Then run:
```powershell
python E:\story-engine-workspace\red-poppy\validation\validate_against_screenshot.py `
  --ref  E:\story-engine-workspace\red-poppy\validation\independent_refs\iron_golem\front.png `
  --cand E:\story-engine-workspace\red-poppy\validation\out\iron_golem\iter_02_box_uv\front.png `
  --out  E:\story-engine-workspace\red-poppy\validation\out\iron_golem\independent_front
```

> Note: The 4 existing screenshots in `%APPDATA%\.minecraft\screenshots\` were inspected — they show a BSL-lit house/portal and a jungle biome (great lighting reference!), with no close-up Iron Golem.
