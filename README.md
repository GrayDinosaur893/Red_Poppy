<div align="center">

<img src="docs/assets/cover_the_little_red_poppy.png" alt="The Little Red Poppy — Iron Golem offering a single red poppy from a Baby Villager's point of view" width="100%" />

# THE LITTLE RED POPPY

*A Minecraft-inspired cinematic storytelling, voxel rendering and visual intelligence project.*

[![Live Experience](https://img.shields.io/badge/Project_World-GitHub_Pages-e11d48?style=flat-square)](https://graydinosaur893.github.io/Red_Poppy/)
[![Blender 5.3.1](https://img.shields.io/badge/Blender-5.3.1_EEVEE-161920?style=flat-square)](https://www.blender.org/)
[![Phase 2 Validation](https://img.shields.io/badge/Phase_2_Screenshots-PENDING-7f1d1d?style=flat-square)](validation/ASSET_APPROVAL_LEDGER.md)

</div>

A Blender-based voxel filmmaking pipeline and **Visual Intelligence Engine** built for RTX 4050 6GB. Explore the interactive **Three.js world experience** inside [`docs/`](docs/) (configured for GitHub Pages via `.github/workflows/pages.yml`).

> **Note:** Live GitHub Pages URL will activate once `.github/workflows/pages.yml` and `docs/` are pushed and **Settings → Pages → GitHub Actions** is enabled (see [docs/GITHUB_SETUP.md](docs/GITHUB_SETUP.md)).

## Quick Start

```powershell
# Visual Intelligence Engine (SQLite + Iron Golem acceptance test + offline dashboard)
python intelligence/cli.py eval-golem
python intelligence/cli.py dashboard

# Preview the project website locally
python -m http.server 8000 --directory docs

# Render one production shot strip
blender --background --python production/render_strip.py -- `
  --config production/shot_configs/scene_004.json `
  --shot S004_SH003 --res 960x540 --samples 8 --quality preview --mode preview
```

## Documentation & Entry Points
- **Interactive World Site:** [`docs/index.html`](docs/index.html)
- **GitHub Metadata & Social Preview Guide:** [`docs/GITHUB_SETUP.md`](docs/GITHUB_SETUP.md) (`docs/assets/social_preview_1280x640.png`)
- **Changelog:** [`CHANGELOG.md`](CHANGELOG.md) · **Contributing:** [`CONTRIBUTING.md`](CONTRIBUTING.md)
- **Visual Intelligence Audit:** [`intelligence/AUDIT.md`](intelligence/AUDIT.md)
- **Storyboard:** [`production/storyboard/STORYBOARD.md`](production/storyboard/STORYBOARD.md)
- **Asset Approval Ledger:** [`validation/ASSET_APPROVAL_LEDGER.md`](validation/ASSET_APPROVAL_LEDGER.md)

## Asset Hygiene
Extracted Mojang textures (`reference/vanilla_26.1.1/` and `reference/*_composited.png`) are local-only and gitignored. Original code belongs to `GrayDinosaur893`. Minecraft is a trademark of Mojang AB.
