"""Vanilla-matched original 16x16 voxel textures for 'THE LITTLE RED POPPY'.

Closely studies reference/reference_sheet.png (Minecraft Java 26.1.1) for palette
harmony, organic cluster shapes, vine placement, and alpha-cutout flower sprites,
while remaining clean and original.
"""
from pathlib import Path
import random
from PIL import Image

TEX_DIR = Path(__file__).resolve().parent / "tex"


def _hex(c: str, a: int = 255):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)


def _organic_fill(palette_hex, seed, size=16, weights=None, clusters=10):
    rng = random.Random(seed)
    cols = [_hex(c) for c in palette_hex]
    w = weights or [8] + [3] * (len(cols) - 1)
    img = Image.new("RGBA", (size, size), cols[0])
    px = img.load()
    for y in range(size):
        for x in range(size):
            px[x, y] = rng.choices(cols, weights=w, k=1)[0]
    for _ in range(clusters):
        cx, cy = rng.randrange(0, size - 1), rng.randrange(0, size - 1)
        col = rng.choice(cols[1:])
        px[cx, cy] = col
        px[cx + 1, cy] = col
        if rng.random() < 0.6:
            px[cx, cy + 1] = col
    return img


def _make_grass_top(seed=11):
    # Plains biome green (tinted like vanilla grass_block_top * colormap/grass.png)
    return _organic_fill(
        ("#83b54e", "#76a844", "#91c25a", "#6b9b3c"),
        seed,
        weights=[12, 6, 5, 3],
        clusters=12,
    )


def _make_dirt(seed=13):
    # Warm earthy brown with occasional soft pebble specs matching vanilla dirt
    img = _organic_fill(
        ("#866043", "#78553b", "#946b4c", "#6c4b33"),
        seed,
        weights=[13, 6, 5, 2],
        clusters=10,
    )
    px = img.load()
    pebble = _hex("#7c756d")
    for x, y in ((3, 6), (11, 4), (7, 12), (13, 11)):
        px[x, y] = pebble
    return img


def _make_grass_side(seed=12):
    rng = random.Random(seed)
    img = _make_dirt(seed + 100)
    px = img.load()
    g_mid = _hex("#83b54e")
    g_hi = _hex("#91c25a")
    g_lo = _hex("#69993a")
    lips = [4, 5, 4, 3, 4, 5, 6, 4, 3, 4, 5, 4, 3, 5, 4, 4]
    for x in range(16):
        lip = lips[x]
        for y in range(lip):
            if y == lip - 1:
                px[x, y] = g_lo
            elif y <= 1 and rng.random() < 0.4:
                px[x, y] = g_hi
            else:
                px[x, y] = g_mid
    return img


def _make_cobble(seed=14):
    """Organic irregular rounded cobblestone clusters (NOT brick grid!)."""
    rng = random.Random(seed)
    # Use a 16x16 Voronoi-like irregular stone map from 11 deterministic seeds
    centers = [
        (2, 2, "#9a9a9c"), (8, 1, "#828285"), (14, 3, "#a3a3a6"),
        (4, 7, "#8a8a8d"), (10, 6, "#969699"), (1, 11, "#7c7c80"),
        (7, 11, "#a0a0a3"), (13, 10, "#858589"), (4, 15, "#929295"),
        (11, 15, "#7e7e82"), (15, 14, "#9b9b9e"),
    ]
    dark = _hex("#5d5d61")
    hi = _hex("#b0b0b4")
    img = Image.new("RGBA", (16, 16), dark)
    px = img.load()
    owner = [[0] * 16 for _ in range(16)]
    for y in range(16):
        for x in range(16):
            best_i, best_d = 0, 9999
            for i, (cx, cy, _) in enumerate(centers):
                # toroidal distance so tile repeats seamlessly
                dx = min(abs(x - cx), 16 - abs(x - cx))
                dy = min(abs(y - cy), 16 - abs(y - cy))
                d = dx * dx + dy * dy + (rng.random() * 0.25)
                if d < best_d:
                    best_d, best_i = d, i
            owner[y][x] = best_i

    for y in range(16):
        for x in range(16):
            i = owner[y][x]
            base = _hex(centers[i][2])
            # Edge detection for soft organic mortar seam
            diff = (
                owner[y][(x + 1) % 16] != i
                or owner[(y + 1) % 16][x] != i
            )
            if diff:
                px[x, y] = dark
            elif owner[(y - 1) % 16][x] != i:
                px[x, y] = hi
            else:
                px[x, y] = base
    return img


def _make_planks(seed=15):
    rng = random.Random(seed)
    c1, c2, c3, seam = _hex("#b68f56"), _hex("#a68049"), _hex("#c29b62"), _hex("#7e5e32")
    img = Image.new("RGBA", (16, 16), c1)
    px = img.load()
    for y in range(16):
        for x in range(16):
            if y % 4 == 3:
                px[x, y] = seam
            elif y % 4 == 0 and rng.random() < 0.35:
                px[x, y] = c3
            else:
                px[x, y] = rng.choices((c1, c2, c3), weights=[10, 4, 3], k=1)[0]
    for row, xj in ((0, 8), (1, 13), (2, 4), (3, 11)):
        for dy in range(3):
            px[xj, row * 4 + dy] = seam
    return img


def _make_leaves(seed=17):
    # Lush plains oak foliage with subtle dark leaf depth holes (no harsh black static)
    return _organic_fill(
        ("#589635", "#4c822d", "#6aa842", "#3b6622"),
        seed,
        weights=[11, 7, 5, 4],
        clusters=14,
    )


def _make_snow(seed=16):
    return _organic_fill(
        ("#f4f8fc", "#eaf1f8", "#ffffff", "#dfe9f4"),
        seed,
        weights=[16, 5, 5, 2],
        clusters=6,
    )


def _make_golem_plate(seed=30, vines=False):
    """Authentic cream-grey iron golem plate with soft shading & delicate climbing vines."""
    rng = random.Random(seed)
    base = _hex("#dbd6ca")
    soft = _hex("#cfcabd")
    hi = _hex("#e6e2d8")
    shade = _hex("#bfb9ac")
    vine = _hex("#5d8c3e")
    vine_d = _hex("#466b2d")

    img = Image.new("RGBA", (16, 16), base)
    px = img.load()
    for y in range(16):
        for x in range(16):
            if y == 0 or x == 0:
                px[x, y] = hi
            elif y == 15 or x == 15:
                px[x, y] = shade
            elif rng.random() < 0.16:
                px[x, y] = soft
            elif rng.random() < 0.08:
                px[x, y] = shade
            else:
                px[x, y] = base

    if vines:
        # Delicate climbing vanilla-style vine strands
        strand = [
            (3, 1), (3, 2), (4, 2), (4, 3), (4, 4), (3, 4), (3, 5), (3, 6), (2, 6), (2, 7),
            (3, 8), (3, 9), (4, 9), (4, 10), (3, 11), (11, 10), (12, 11), (12, 12), (11, 12), (11, 13), (12, 14),
        ]
        for vx, vy in strand:
            px[vx, vy] = vine if (vx + vy) % 2 == 0 else vine_d
    return img


def _make_villager_robe(base_hex, shade_hex, trim_hex, seed):
    rng = random.Random(seed)
    base, shade, trim = _hex(base_hex), _hex(shade_hex), _hex(trim_hex)
    img = Image.new("RGBA", (16, 16), base)
    px = img.load()
    for y in range(16):
        for x in range(16):
            if y >= 13:
                px[x, y] = trim
            elif x in (0, 15) or y == 0:
                px[x, y] = shade
            elif rng.random() < 0.15:
                px[x, y] = shade
            else:
                px[x, y] = base
    return img


def _make_face(skin_hex, skin_shade, eye_white, pupil, mouth, brow, mood, unibrow=False):
    base, shade = _hex(skin_hex), _hex(skin_shade)
    img = Image.new("RGBA", (16, 16), base)
    px = img.load()
    for x in range(16):
        px[x, 0] = shade
        px[x, 15] = shade

    ew, pu, mo, br = _hex(eye_white), _hex(pupil), _hex(mouth), _hex(brow)

    def rect(x0, y0, x1, y1, col):
        for yy in range(max(0, y0), min(16, y1)):
            for xx in range(max(0, x0), min(16, x1)):
                px[xx, yy] = col

    if mood == "scared":
        rect(2, 5, 6, 9, ew); rect(10, 5, 14, 9, ew)
        rect(4, 6, 6, 8, pu); rect(10, 6, 12, 8, pu)
        rect(2, 3, 6, 4, br); rect(10, 3, 14, 4, br)
        rect(6, 12, 10, 14, mo)
    elif mood == "surprised":
        rect(2, 5, 6, 9, ew); rect(10, 5, 14, 9, ew)
        rect(4, 6, 6, 8, pu); rect(10, 6, 12, 8, pu)
        rect(2, 3, 6, 4, br); rect(10, 3, 14, 4, br)
        rect(7, 12, 9, 14, mo)
    elif mood == "happy":
        rect(2, 6, 6, 8, ew); rect(10, 6, 14, 8, ew)
        rect(3, 6, 5, 8, pu); rect(11, 6, 13, 8, pu)
        rect(2, 4, 6, 5, br); rect(10, 4, 14, 5, br)
        rect(5, 12, 11, 13, mo)
    elif mood == "soft":
        rect(2, 7, 6, 9, ew); rect(10, 7, 14, 9, ew)
        rect(3, 7, 5, 9, pu); rect(11, 7, 13, 9, pu)
        rect(2, 5, 6, 6, br); rect(10, 5, 14, 6, br)
        rect(6, 12, 10, 13, mo)
    elif mood == "angry":
        rect(2, 6, 6, 8, ew); rect(10, 6, 14, 8, ew)
        rect(3, 6, 5, 8, pu); rect(11, 6, 13, 8, pu)
        rect(2, 4, 6, 5, br); rect(10, 4, 14, 5, br)
        rect(5, 11, 11, 13, mo)
    else:
        rect(2, 6, 6, 9, ew); rect(10, 6, 14, 9, ew)
        rect(4, 7, 6, 9, pu); rect(10, 7, 12, 9, pu)
        if unibrow:
            rect(2, 4, 14, 5, br)
        else:
            rect(2, 4, 6, 5, br); rect(10, 4, 14, 5, br)
        rect(6, 12, 10, 13, mo)
    return img


def _make_poppy_sprite():
    """Crisp 16x16 alpha-cutout red poppy sprite matching vanilla crossed-plane look."""
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    stem = _hex("#3b7d2c")
    stem_d = _hex("#2b5e20")
    red_b = _hex("#d92128")
    red_h = _hex("#f03a3a")
    red_d = _hex("#a3141c")
    core = _hex("#2e0f0f")

    # Curved stem & twin leaves (bottom y=15 up to y=7)
    for x, y, c in (
        (7, 15, stem_d), (8, 15, stem), (7, 14, stem), (8, 14, stem_d),
        (7, 13, stem), (6, 13, stem_d), (5, 12, stem), (9, 13, stem), (10, 12, stem_d),
        (7, 12, stem), (8, 11, stem), (8, 10, stem_d), (7, 9, stem), (7, 8, stem),
    ):
        px[x, y] = c

    # Cupped crimson poppy petals (y=3..8)
    petal_rows = [
        (3, 5, 10, red_h),
        (4, 4, 11, red_b),
        (5, 4, 11, red_b),
        (6, 4, 11, red_d),
        (7, 5, 10, red_d),
    ]
    for y, x0, x1, col in petal_rows:
        for x in range(x0, x1 + 1):
            px[x, y] = col
    # Highlights and dark center
    px[5, 3] = red_h; px[6, 3] = red_h; px[7, 4] = red_h
    px[7, 5] = core; px[8, 5] = core; px[7, 6] = core; px[8, 6] = core
    return img


def _save(name: str, img: Image.Image):
    path = TEX_DIR / f"{name}.png"
    img.save(path)
    return path


def generate_all():
    TEX_DIR.mkdir(parents=True, exist_ok=True)
    generated = []

    generated.append(_save("grass_top", _make_grass_top(11)))
    generated.append(_save("grass_side", _make_grass_side(12)))
    generated.append(_save("dirt", _make_dirt(13)))
    generated.append(_save("cobble", _make_cobble(14)))
    generated.append(_save("oak_planks", _make_planks(15)))
    generated.append(_save("snow", _make_snow(16)))
    generated.append(_save("leaves", _make_leaves(17)))
    generated.append(_save("path", _organic_fill(("#b8a172", "#a99265", "#c4ae7f", "#9b8459"), 18, weights=[12, 6, 5, 2])))

    # Baby villager (warm plains brown robe + darker sash/hem matching vanilla villager)
    generated.append(_save("bv_skin", _organic_fill(("#c49370", "#b88764", "#ce9f7c", "#ad7c5a"), 20, weights=[16, 5, 4, 2], clusters=6)))
    generated.append(_save("bv_robe", _make_villager_robe("#78553b", "#644630", "#4f3624", 21)))
    generated.append(_save("bv_trim", _make_villager_robe("#5b3f2b", "#4a3322", "#3b281a", 22)))
    for mood in ("neutral", "scared", "surprised", "happy", "soft"):
        generated.append(_save(
            f"bv_face_{mood}",
            _make_face("#c49370", "#ad7c5a", "#f7f7f7", "#3a7d3a", "#4a2a1d", "#4f3624", mood, unibrow=True)
        ))

    # Iron Golem (cream-grey brushed plates + delicate climbing vines)
    generated.append(_save("golem_body", _make_golem_plate(30, vines=False)))
    generated.append(_save("golem_moss", _make_golem_plate(31, vines=True)))
    for mood in ("neutral", "soft"):
        generated.append(_save(
            f"golem_face_{mood}",
            _make_face("#dbd6ca", "#bfb9ac", "#2a241f", "#d63228", "#6e685e", "#59534b", mood, unibrow=True)
        ))

    # Zombie (exact vanilla cyan-teal shirt + indigo pants + sage green skin)
    generated.append(_save("zombie_skin", _organic_fill(("#5b8447", "#4f743e", "#699453", "#446535"), 40, weights=[14, 6, 5, 2], clusters=8)))
    generated.append(_save("zombie_shirt", _make_villager_robe("#2e8a94", "#24727a", "#1d5d63", 41)))
    generated.append(_save("zombie_pants", _make_villager_robe("#3b3f73", "#30345f", "#25284a", 42)))
    for mood in ("angry", "neutral"):
        generated.append(_save(
            f"zombie_face_{mood}",
            _make_face("#5b8447", "#446535", "#141d11", "#8ce05a", "#1d2a19", "#2a3b23", mood, unibrow=False)
        ))

    # Alpha-cutout red poppy sprite
    generated.append(_save("poppy_sprite", _make_poppy_sprite()))
    print(f"Generated {len(generated)} vanilla-matched 16x16 PNG textures in {TEX_DIR}")
    return generated


if __name__ == "__main__":
    generate_all()
