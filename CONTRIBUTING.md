# Contributing to The Little Red Poppy

Thank you for helping improve this project. Please follow these engineering and asset-hygiene rules:

## Ground Rules
1. **Never commit copyrighted Mojang assets.** Keep `reference/vanilla_26.1.1/`, `reference/reference_sheet.png`, and `reference/*_composited.png` local and gitignored.
2. **Never fabricate metrics, renders, or validation results.** Every score, screenshot, and benchmark must come from a real run.
3. **Preserve approved history.** Do not overwrite approved entity specs, baseline configurations, or past validation reports without creating a versioned change.
4. **Keep `docs/` lightweight.** The GitHub Pages website must stay fast on mobile and provide a fallback if WebGL is unavailable.
5. **Respect `-Y` forward coordinates.** In Blender rigs, `+90°` yaw faces `+X` and `-90°` yaw faces `-X`.

## Local Checks Before Opening a PR
- Run the Visual Intelligence end-to-end test:
  ```powershell
  python intelligence/cli.py eval-golem
  ```
- Verify all image and internal links inside `README.md` and `docs/`.
- Preview any `docs/` website changes locally:
  ```powershell
  python -m http.server 8000 --directory docs
  ```
