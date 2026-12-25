"""Automated Website QC Validator for Red Poppy GitHub Pages / Cloudflare Workers site."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DOCS = ROOT / "docs"


def run_qc() -> dict:
    checks = []

    def check(name: str, ok: bool, detail: str):
        checks.append({"check": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    html_p = DOCS / "index.html"
    css_p = DOCS / "styles.css"
    js_p = DOCS / "app.js"
    wrangler_p = ROOT / "wrangler.jsonc"

    check("core_files_exist", all(p.exists() for p in (html_p, css_p, js_p)), "index.html, styles.css, app.js present")

    # Local asset link verification
    html_txt = html_p.read_text(encoding="utf8")
    refs = re.findall(r'(?:src|href)="((?!https?://|#)[^"]+)"', html_txt)
    missing = [r for r in refs if not (DOCS / r).exists()]
    check("local_links_valid", len(missing) == 0, f"{len(refs)} checked, {len(missing)} missing: {missing}")

    # Procedural noise & pixel fidelity markers
    js_txt = js_p.read_text(encoding="utf8")
    check("procedural_noise_textures", "makePixelTex" in js_txt and "NearestFilter" in js_txt, "Seeded 16x16 NearestFilter textures active")
    check("webgl_fallback_and_a11y", "enableStaticFallback" in js_txt and "prefers-reduced-motion" in js_txt, "Fallback & reduced-motion supported")

    # Image size budget check (< 4 MB each for fast static delivery)
    oversized = []
    for img in (DOCS / "assets").glob("*"):
        if img.suffix.lower() in (".png", ".jpg") and img.stat().st_size > 4 * 1024 * 1024:
            oversized.append(f"{img.name} ({img.stat().st_size/1024/1024:.1f} MB)")
    check("asset_size_budget", len(oversized) == 0, f"0 oversized" if not oversized else f"Oversized: {oversized}")

    # Social preview < 1 MB GitHub limit
    sp_jpg = DOCS / "assets" / "social_preview_1280x640.jpg"
    sp_png = DOCS / "assets" / "social_preview_1280x640.png"
    check("social_preview_under_1mb", sp_jpg.exists() and sp_jpg.stat().st_size < 1_000_000 and sp_png.exists() and sp_png.stat().st_size < 1_000_000, f"jpg={sp_jpg.stat().st_size/1024:.1f}KB, png={sp_png.stat().st_size/1024:.1f}KB")

    # Cloudflare wrangler.jsonc check
    wr_txt = wrangler_p.read_text(encoding="utf8") if wrangler_p.exists() else ""
    check("wrangler_assets_dir", '"./docs"' in wr_txt, "wrangler.jsonc points assets.directory to ./docs")

    passed = sum(1 for c in checks if c["status"] == "PASS")
    return {"passed": passed, "total": len(checks), "all_pass": passed == len(checks), "checks": checks}


if __name__ == "__main__":
    res = run_qc()
    print(json.dumps(res, indent=2))
    raise SystemExit(0 if res["all_pass"] else 1)
