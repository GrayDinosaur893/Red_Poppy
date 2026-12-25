"""Phase 2: Independent Screenshot Validator (separates geometry, silhouette, texture & lighting).

Compares a Blender entity render against an independently captured vanilla Minecraft
in-game screenshot (after cropping to the entity). Explicitly separates:
  - SOURCE_DERIVED_BOX_UV_FIDELITY  (model vs its own extracted vanilla atlas)
  - INDEPENDENT_SCREENSHOT_SIMILARITY (model vs real in-game Minecraft capture)
"""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


def _load_rgb(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32) / 255.0


def _load_rgba(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.float32) / 255.0


def _resize_to(arr: np.ndarray, size_hw: tuple[int, int]) -> np.ndarray:
    im = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8))
    return np.asarray(im.resize((size_hw[1], size_hw[0]), Image.BILINEAR), dtype=np.float32) / 255.0


def _luma(rgb: np.ndarray) -> np.ndarray:
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def _ssim_rgb(x: np.ndarray, y: np.ndarray, win: int = 8) -> float:
    lx, ly = _luma(x), _luma(y)
    h, w = (lx.shape[0] // win) * win, (lx.shape[1] // win) * win
    xb = lx[:h, :w].reshape(h // win, win, w // win, win).transpose(0, 2, 1, 3).reshape(-1, win * win)
    yb = ly[:h, :w].reshape(h // win, win, w // win, win).transpose(0, 2, 1, 3).reshape(-1, win * win)
    mx, my = xb.mean(axis=1), yb.mean(axis=1)
    vx, vy = xb.var(axis=1), yb.var(axis=1)
    cxy = ((xb - mx[:, None]) * (yb - my[:, None])).mean(axis=1)
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    return float((((2 * mx * my + c1) * (2 * cxy + c2)) / ((mx * mx + my * my + c1) * (vx + vy + c2))).mean())


def validate_pair(ref_screenshot: Path, cand_render: Path, out_dir: Path, ref_mask_path: Path | None = None):
    out_dir.mkdir(parents=True, exist_ok=True)
    ref = _load_rgb(ref_screenshot)
    cand_rgba = _load_rgba(cand_render)
    h, w = ref.shape[:2]

    # Composite candidate on ref mean edge background if transparent
    cand_rgb = _resize_to(cand_rgba[..., :3], (h, w))
    cand_a = _resize_to(np.repeat(cand_rgba[..., 3:4], 3, axis=2), (h, w))[..., 0]
    border = np.concatenate([ref[0, :], ref[-1, :], ref[:, 0], ref[:, -1]], axis=0).mean(axis=0)
    cand_comp = cand_rgb * cand_a[..., None] + border * (1.0 - cand_a[..., None])

    # 1. Geometry / Aspect Ratio
    ys, xs = np.nonzero(cand_a > 0.1)
    cand_aspect = float((xs.max() - xs.min() + 1) / max(1, (ys.max() - ys.min() + 1))) if len(xs) else 0.0
    ref_aspect = float(w / max(1, h))
    geom_score = float(max(0.0, 1.0 - abs(cand_aspect - ref_aspect) / max(ref_aspect, 1e-4)))

    # 2. Silhouette IoU (only valid if user provides an independent binary mask for the screenshot)
    sil_iou = None
    if ref_mask_path and ref_mask_path.exists():
        rm = np.asarray(Image.open(ref_mask_path).convert("L").resize((w, h)), dtype=np.float32) / 255.0 > 0.5
        cm = cand_a > 0.1
        union = np.logical_or(rm, cm).sum()
        sil_iou = float(np.logical_and(rm, cm).sum() / union) if union else 0.0

    # 3. Texture / Structural Similarity (normalized luminance + mean-centered RGB)
    ssim_val = _ssim_rgb(ref, cand_comp)
    fg = cand_a > 0.1
    if fg.sum():
        color_err = np.abs(ref[fg] - cand_comp[fg]).mean()
        tex_color_sim = float(max(0.0, 1.0 - color_err))
    else:
        tex_color_sim = 0.0

    # 4. Lighting Similarity (mean luminance & contrast match)
    rl, cl = _luma(ref), _luma(cand_comp)
    mean_err = abs(float(rl.mean() - cl.mean()))
    std_err = abs(float(rl.std() - cl.std()))
    lighting_score = float(max(0.0, 1.0 - (mean_err + std_err)))

    # Save visual comparison strip
    diff = np.clip(np.abs(ref - cand_comp).mean(axis=2) * 3.0, 0.0, 1.0)
    heat = np.zeros_like(ref)
    heat[..., 0] = diff
    heat[..., 1] = np.clip(diff * 1.4 - 0.5, 0.0, 1.0) * 0.7
    heat[..., 2] = np.clip(1.0 - diff, 0.0, 1.0) * 0.15

    strip = Image.new("RGB", (w * 3, h + 30), (22, 24, 30))
    strip.paste(Image.fromarray((ref * 255).astype(np.uint8)), (0, 30))
    strip.paste(Image.fromarray((cand_comp * 255).astype(np.uint8)), (w, 30))
    strip.paste(Image.fromarray((heat * 255).astype(np.uint8)), (w * 2, 30))
    d = ImageDraw.Draw(strip)
    sil_txt = f"{sil_iou*100:.2f}%" if sil_iou is not None else "n/a (no mask)"
    d.text((8, 8), f"INDEPENDENT | REF / CAND / DIFF | Geom={geom_score*100:.1f}% Sil={sil_txt} SSIM={ssim_val*100:.1f}% Color={tex_color_sim*100:.1f}% Light={lighting_score*100:.1f}%", fill=(235, 238, 245))
    strip.save(out_dir / "independent_diff.png")

    report = {
        "validation_type": "INDEPENDENT_SCREENSHOT_SIMILARITY",
        "source_screenshot": str(ref_screenshot),
        "candidate_render": str(cand_render),
        "geometry_aspect_score": round(geom_score, 4),
        "silhouette_iou": round(sil_iou, 4) if sil_iou is not None else None,
        "texture_ssim": round(ssim_val, 4),
        "texture_color_sim": round(tex_color_sim, 4),
        "lighting_match": round(lighting_score, 4),
    }
    (out_dir / "independent_report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True, help="Cropped vanilla in-game screenshot PNG")
    ap.add_argument("--cand", required=True, help="Matching Blender render PNG")
    ap.add_argument("--out", required=True, help="Output folder")
    ap.add_argument("--mask", default=None, help="Optional binary silhouette mask for the screenshot")
    args = ap.parse_args()
    validate_pair(Path(args.ref), Path(args.cand), Path(args.out), Path(args.mask) if args.mask else None)
