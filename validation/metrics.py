"""Honest, reusable image similarity metrics & difference-map generator.

Computes per-angle:
  - silhouette_iou: foreground alpha mask IoU (0..1)
  - ssim: structural similarity index (0..1, windowed 8x8 luminance)
  - color_sim: 1 - mean L1 RGB error over union mask (0..1)
  - bbox_match: 1 - mean(|dw|/rw, |dh|/rh) on foreground bounding boxes
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


def _load_rgba(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGBA"), dtype=np.float32) / 255.0


def _fg_mask(rgba: np.ndarray, thr: float = 0.1) -> np.ndarray:
    return rgba[..., 3] > thr


def _bbox(mask: np.ndarray):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def silhouette_iou(a: np.ndarray, b: np.ndarray) -> float:
    ma, mb = _fg_mask(a), _fg_mask(b)
    union = np.logical_or(ma, mb).sum()
    if union == 0:
        return 1.0
    return float(np.logical_and(ma, mb).sum() / union)


def bbox_metrics(a: np.ndarray, b: np.ndarray) -> dict:
    ba, bb = _bbox(_fg_mask(a)), _bbox(_fg_mask(b))
    if not ba or not bb:
        return {"bbox_match": 0.0, "dw_px": 999, "dh_px": 999}
    wa, ha = ba[2] - ba[0], ba[3] - ba[1]
    wb, hb = bb[2] - bb[0], bb[3] - bb[1]
    dw, dh = wb - wa, hb - ha
    err = 0.5 * (abs(dw) / max(1, wa) + abs(dh) / max(1, ha))
    return {"bbox_match": float(max(0.0, 1.0 - err)), "dw_px": dw, "dh_px": dh, "ref_wh": [wa, ha], "cand_wh": [wb, hb]}


def _to_luma(rgba: np.ndarray) -> np.ndarray:
    # Composite onto neutral dark-mid background so alpha edges remain measurable
    bg = 0.18
    rgb = rgba[..., :3] * rgba[..., 3:4] + bg * (1.0 - rgba[..., 3:4])
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def ssim_score(a: np.ndarray, b: np.ndarray, win: int = 8) -> float:
    """Block-windowed SSIM on composited luminance (no artificial inflation)."""
    x, y = _to_luma(a), _to_luma(b)
    h, w = (x.shape[0] // win) * win, (x.shape[1] // win) * win
    xb = x[:h, :w].reshape(h // win, win, w // win, win).transpose(0, 2, 1, 3).reshape(-1, win * win)
    yb = y[:h, :w].reshape(h // win, win, w // win, win).transpose(0, 2, 1, 3).reshape(-1, win * win)

    mx, my = xb.mean(axis=1), yb.mean(axis=1)
    vx, vy = xb.var(axis=1), yb.var(axis=1)
    cxy = ((xb - mx[:, None]) * (yb - my[:, None])).mean(axis=1)

    c1, c2 = 0.01 ** 2, 0.03 ** 2
    num = (2.0 * mx * my + c1) * (2.0 * cxy + c2)
    den = (mx * mx + my * my + c1) * (vx + vy + c2)
    return float((num / den).mean())


def color_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """1 - mean absolute RGB error across the foreground union mask."""
    union = np.logical_or(_fg_mask(a), _fg_mask(b))
    if union.sum() == 0:
        return 1.0
    ra = a[..., :3] * a[..., 3:4]
    rb = b[..., :3] * b[..., 3:4]
    diff = np.abs(ra - rb).mean(axis=2)
    return float(max(0.0, 1.0 - diff[union].mean()))


def compare_and_save_diff(ref_path: Path, cand_path: Path, diff_out: Path, title: str = "") -> dict:
    a, b = _load_rgba(ref_path), _load_rgba(cand_path)
    iou = silhouette_iou(a, b)
    ss = ssim_score(a, b)
    cs = color_similarity(a, b)
    bm = bbox_metrics(a, b)

    # Composite RGB on dark slate for human readability
    def comp(arr):
        bg = np.array([0.12, 0.13, 0.16], dtype=np.float32)
        return np.clip((arr[..., :3] * arr[..., 3:4] + bg * (1.0 - arr[..., 3:4])) * 255.0, 0, 255).astype(np.uint8)

    ra_u = comp(a)
    rb_u = comp(b)

    # False-color difference heatmap (red = high error, dark = zero error)
    err = np.abs(a[..., :3] * a[..., 3:4] - b[..., :3] * b[..., 3:4]).mean(axis=2)
    alpha_err = np.abs(a[..., 3] - b[..., 3]) * 0.8
    mag = np.clip((err + alpha_err) * 3.0, 0.0, 1.0)
    heat = np.zeros_like(ra_u)
    heat[..., 0] = (mag * 255).astype(np.uint8)
    heat[..., 1] = (np.clip(mag * 1.4 - 0.5, 0.0, 1.0) * 180).astype(np.uint8)
    heat[..., 2] = (np.clip(1.0 - mag, 0.0, 1.0) * 40).astype(np.uint8)

    h, w, _ = ra_u.shape
    strip = Image.new("RGB", (w * 3, h + 28), (24, 26, 32))
    strip.paste(Image.fromarray(ra_u), (0, 28))
    strip.paste(Image.fromarray(rb_u), (w, 28))
    strip.paste(Image.fromarray(heat), (w * 2, 28))
    d = ImageDraw.Draw(strip)
    lbl = f"{title} | REF  /  CAND  /  DIFF  |  IoU={iou*100:.2f}%  SSIM={ss*100:.2f}%  Color={cs*100:.2f}%  BBox={bm['bbox_match']*100:.2f}%"
    d.text((8, 7), lbl, fill=(235, 238, 245))
    diff_out.parent.mkdir(parents=True, exist_ok=True)
    strip.save(diff_out)

    return {
        "silhouette_iou": round(iou, 5),
        "ssim": round(ss, 5),
        "color_sim": round(cs, 5),
        **bm,
    }
