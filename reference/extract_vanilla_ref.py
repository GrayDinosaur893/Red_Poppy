"""Extract ONLY required reference assets for 'THE LITTLE RED POPPY' from local vanilla Minecraft 26.1.1.jar.

READ-ONLY on original game files. Copies selected assets into red-poppy/reference/vanilla_26.1.1/
and generates ASSET_INVENTORY.md + reference_sheet.png.
"""
import json
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw

JAR_PATH = Path(r"C:\Users\DIVYANSH\AppData\Roaming\.minecraft\versions\26.1.1\26.1.1.jar")
REF_ROOT = Path(__file__).resolve().parent
OUT_ROOT = REF_ROOT / "vanilla_26.1.1"

BLOCK_PREFIXES = (
    "grass_block_", "dirt", "coarse_dirt", "dirt_path_", "podzol_",
    "cobblestone", "mossy_cobblestone", "stone", "deepslate", "gravel",
    "snow", "powder_snow", "ice", "packed_ice",
    "oak_log", "oak_planks", "oak_leaves", "oak_sapling", "oak_door_", "oak_fence",
    "spruce_log", "spruce_planks", "spruce_leaves", "spruce_door_",
    "birch_log", "birch_planks", "birch_leaves",
    "water_still", "water_flow",
    "poppy", "dandelion", "cornflower", "oxeye_daisy", "short_grass", "fern",
    "red_mushroom", "brown_mushroom", "red_mushroom_block", "brown_mushroom_block", "mushroom_stem",
    "wheat_stage", "farmland", "hay_block_",
    "torch", "lantern", "campfire_", "glass", "white_wool", "red_bed",
    "furnace_", "crafting_table_", "bookshelf", "blast_furnace_", "brewing_stand", "anvil",
)

ENTITY_SUBPATHS = (
    "textures/entity/villager/",
    "textures/entity/iron_golem/",
    "textures/entity/zombie/zombie.png",
    "textures/entity/fox/",
    "textures/entity/wolf/",
    "textures/entity/rabbit/",
    "textures/entity/sheep/",
)

PARTICLE_PREFIXES = (
    "flame", "big_smoke_", "smoke", "angry", "heart", "happy", "glint",
    "snowflake", "splash_", "bubble", "note", "spark_",
)

ENV_EXACT = (
    "assets/minecraft/textures/environment/clouds.png",
    "assets/minecraft/textures/environment/snow.png",
    "assets/minecraft/textures/environment/rain.png",
    "assets/minecraft/textures/environment/celestial/sun.png",
    "assets/minecraft/textures/environment/celestial/moon/full_moon.png",
)


def _wants_block(stem: str) -> bool:
    for pref in BLOCK_PREFIXES:
        if pref.endswith("_"):
            if stem.startswith(pref):
                return True
        elif stem == pref or stem.startswith(pref + "_"):
            return True
    return False


def _wants(entry: str) -> str | None:
    if not entry.startswith("assets/minecraft/") or entry.endswith("/"):
        return None
    rel = entry[len("assets/minecraft/"):]
    p = Path(rel)

    if rel.startswith("textures/block/") and rel.endswith(".png"):
        if _wants_block(p.stem):
            return "block_textures"
    elif rel.startswith("blockstates/") and rel.endswith(".json"):
        if _wants_block(p.stem):
            return "blockstates"
    elif rel.startswith("models/block/") and rel.endswith(".json"):
        if _wants_block(p.stem):
            return "block_models"
    elif rel.startswith("textures/entity/") and rel.endswith(".png"):
        for sub in ENTITY_SUBPATHS:
            if rel.startswith(sub) or rel == sub:
                return "entity_textures"
    elif rel.startswith("textures/colormap/") and rel.endswith(".png"):
        return "colormaps"
    elif entry in ENV_EXACT:
        return "environment"
    elif rel.startswith("textures/particle/") and rel.endswith(".png"):
        if any(p.stem == pref or p.stem.startswith(pref) for pref in PARTICLE_PREFIXES):
            return "particles"
    return None


def make_contact_sheet():
    """Create a crisp NEAREST-scaled visual reference sheet of key extracted textures."""
    samples = [
        ("grass_top", "textures/block/grass_block_top.png"),
        ("grass_side", "textures/block/grass_block_side.png"),
        ("dirt", "textures/block/dirt.png"),
        ("cobble", "textures/block/cobblestone.png"),
        ("stone", "textures/block/stone.png"),
        ("snow", "textures/block/snow.png"),
        ("oak_planks", "textures/block/oak_planks.png"),
        ("oak_log", "textures/block/oak_log.png"),
        ("oak_leaves", "textures/block/oak_leaves.png"),
        ("spruce_log", "textures/block/spruce_log.png"),
        ("spruce_leaves", "textures/block/spruce_leaves.png"),
        ("poppy", "textures/block/poppy.png"),
        ("dandelion", "textures/block/dandelion.png"),
        ("red_mush", "textures/block/red_mushroom.png"),
        ("brown_mush", "textures/block/brown_mushroom.png"),
        ("water", "textures/block/water_still.png"),
        ("villager", "textures/entity/villager/villager.png"),
        ("v_baby", "textures/entity/villager/villager_baby.png"),
        ("v_plains", "textures/entity/villager/type/plains.png"),
        ("v_snow", "textures/entity/villager/type/snow.png"),
        ("v_lib", "textures/entity/villager/profession/librarian.png"),
        ("v_cleric", "textures/entity/villager/profession/cleric.png"),
        ("v_smith", "textures/entity/villager/profession/weaponsmith.png"),
        ("iron_golem", "textures/entity/iron_golem/iron_golem.png"),
        ("zombie", "textures/entity/zombie/zombie.png"),
        ("fox", "textures/entity/fox/fox.png"),
        ("wolf", "textures/entity/wolf/wolf.png"),
        ("rabbit", "textures/entity/rabbit/white.png"),
        ("sheep", "textures/entity/sheep/sheep.png"),
        ("torch", "textures/block/torch.png"),
        ("lantern", "textures/block/lantern.png"),
        ("wheat7", "textures/block/wheat_stage7.png"),
    ]
    available = [(lbl, OUT_ROOT / "assets/minecraft" / rel) for lbl, rel in samples if (OUT_ROOT / "assets/minecraft" / rel).exists()]
    cols, tile, pad, label_h = 8, 96, 12, 22
    rows = (len(available) + cols - 1) // cols
    W = cols * (tile + pad) + pad
    H = rows * (tile + label_h + pad) + pad + 40
    canvas = Image.new("RGBA", (W, H), (28, 30, 36, 255))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 10), "Vanilla Minecraft 26.1.1 — Local Reference Sheet (READ-ONLY REFERENCE ONLY)", fill=(235, 238, 245, 255))

    for idx, (lbl, path) in enumerate(available):
        r, c = divmod(idx, cols)
        x0 = pad + c * (tile + pad)
        y0 = 40 + pad + r * (tile + label_h + pad)
        draw.rectangle((x0, y0, x0 + tile, y0 + tile), fill=(44, 47, 56, 255), outline=(72, 78, 92, 255))
        im = Image.open(path).convert("RGBA")
        # Crop first frame for animated vertical strips (e.g., water_still)
        if im.height > im.width and im.width in (16, 32):
            im = im.crop((0, 0, im.width, im.width))
        scale = min(tile / im.width, tile / im.height)
        nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
        im_s = im.resize((nw, nh), Image.NEAREST)
        canvas.alpha_composite(im_s, (x0 + (tile - nw) // 2, y0 + (tile - nh) // 2))
        draw.text((x0 + 2, y0 + tile + 4), lbl, fill=(210, 215, 225, 255))

    out_sheet = REF_ROOT / "reference_sheet.png"
    canvas.save(out_sheet)
    return out_sheet, len(available)


def main():
    if not JAR_PATH.exists():
        raise FileNotFoundError(f"Missing JAR: {JAR_PATH}")

    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    inventory = {}

    with zipfile.ZipFile(JAR_PATH, "r") as z:
        ver = json.loads(z.read("version.json").decode("utf8"))
        for info in z.infolist():
            cat = _wants(info.filename)
            if not cat:
                continue
            dst = OUT_ROOT / info.filename
            dst.parent.mkdir(parents=True, exist_ok=True)
            data = z.read(info.filename)
            dst.write_bytes(data)
            meta = {"path": info.filename, "bytes": len(data)}
            if info.filename.endswith(".png"):
                with Image.open(dst) as im:
                    meta["size"] = f"{im.width}x{im.height}"
            inventory.setdefault(cat, []).append(meta)

    sheet_path, sheet_count = make_contact_sheet()

    # Write ASSET_INVENTORY.md
    lines = [
        "# Vanilla Minecraft Asset Inventory — `red-poppy` Reference Library",
        "",
        "> **Local Reference Only:** Extracted read-only from the user's local Minecraft installation as visual ground truth. Original game files were left untouched. Do NOT redistribute extracted Mojang assets publicly.",
        "",
        f"- **Source JAR:** `{JAR_PATH}`",
        f"- **Version:** `Minecraft Java {ver.get('id')}` (pack format: `{ver.get('pack_version')}`)",
        f"- **Extracted Location:** `{OUT_ROOT}`",
        f"- **Reference Sheet:** `reference_sheet.png` ({sheet_count} preview tiles)",
        "",
        "## Summary Counts",
        "",
        "| Category | Files Extracted |",
        "|---|---|",
    ]
    total = 0
    for cat in sorted(inventory):
        cnt = len(inventory[cat])
        total += cnt
        lines.append(f"| `{cat}` | {cnt} |")
    lines.append(f"| **TOTAL** | **{total}** |")
    lines.append("")

    for cat in sorted(inventory):
        lines.append(f"## `{cat}` ({len(inventory[cat])} files)")
        lines.append("")
        lines.append("| Asset Path | Size | Bytes |")
        lines.append("|---|---|---|")
        for m in sorted(inventory[cat], key=lambda x: x["path"]):
            lines.append(f"| `{m['path']}` | {m.get('size', '-')} | {m['bytes']} |")
        lines.append("")

    inv_path = REF_ROOT / "ASSET_INVENTORY.md"
    inv_path.write_text("\n".join(lines), encoding="utf8")
    print(f"Extracted {total} assets -> {OUT_ROOT}")
    print(f"Inventory -> {inv_path}")
    print(f"Reference sheet ({sheet_count} tiles) -> {sheet_path}")


if __name__ == "__main__":
    main()
