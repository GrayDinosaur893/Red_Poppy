"""Build a complete read-only index of every block, entity, particle, colormap, environment texture
in local Minecraft 26.1.1.jar and every lighting/fog/water/cloud/bloom/shadow define in BSL_v10.1.1.zip.
"""
import json
import re
import zipfile
from pathlib import Path

REF_DIR = Path(__file__).resolve().parent
JAR = Path(r"C:\Users\DIVYANSH\AppData\Roaming\.minecraft\versions\26.1.1\26.1.1.jar")
BSL = Path(r"C:\Users\DIVYANSH\AppData\Roaming\.minecraft\shaderpacks\BSL_v10.1.1.zip")


def main():
    idx = {
        "version": "26.1.1",
        "source_jar": str(JAR),
        "source_shaderpack": str(BSL),
        "blocks": [],
        "entities": [],
        "colormaps": [],
        "environment": [],
        "particles": [],
        "bsl_shader_defines": {},
    }

    with zipfile.ZipFile(JAR, "r") as z:
        names = z.namelist()
        idx["blocks"] = sorted(
            Path(n).stem for n in names
            if n.startswith("assets/minecraft/textures/block/") and n.endswith(".png")
        )
        idx["entities"] = sorted(
            n[len("assets/minecraft/textures/entity/"):] for n in names
            if n.startswith("assets/minecraft/textures/entity/") and n.endswith(".png")
        )
        idx["colormaps"] = sorted(
            n[len("assets/minecraft/textures/colormap/"):] for n in names
            if n.startswith("assets/minecraft/textures/colormap/") and n.endswith(".png")
        )
        idx["environment"] = sorted(
            n[len("assets/minecraft/textures/environment/"):] for n in names
            if n.startswith("assets/minecraft/textures/environment/") and n.endswith(".png")
        )
        idx["particles"] = sorted(
            Path(n).stem for n in names
            if n.startswith("assets/minecraft/textures/particle/") and n.endswith(".png")
        )

    pat = re.compile(
        r"^\s*#define\s+"
        r"((?:LIGHT_|AMBIENT_|SKY_|FOG_|BLOCKLIGHT_|BLOOM_|WATER_|CLOUD_|SHADOW_|VOLUMETRIC|TONEMAP)[A-Z0-9_]*)"
        r"\s+([^\s/]+)"
    )
    with zipfile.ZipFile(BSL, "r") as z:
        txt = z.read("shaders/lib/settings.glsl").decode("utf8", "ignore")
        for line in txt.splitlines():
            m = pat.match(line)
            if m:
                idx["bsl_shader_defines"][m.group(1)] = m.group(2)

    out_json = REF_DIR / "FULL_MINECRAFT_INDEX.json"
    out_json.write_text(json.dumps(idx, indent=2), encoding="utf8")

    md = [
        "# BSL v10.1.1 Shader Reference Match",
        "",
        f"- **Source:** `{BSL}` (read-only)",
        f"- **Defines indexed:** {len(idx['bsl_shader_defines'])}",
        "",
        "| Setting | Value |",
        "|---|---|",
    ]
    for k, v in sorted(idx["bsl_shader_defines"].items()):
        md.append(f"| `{k}` | `{v}` |")
    (REF_DIR / "SHADERS_BSL_MATCH.md").write_text("\n".join(md), encoding="utf8")

    print(
        f"INDEXED: {len(idx['blocks'])} blocks, {len(idx['entities'])} entities, "
        f"{len(idx['particles'])} particles, {len(idx['colormaps'])} colormaps, "
        f"{len(idx['environment'])} env, {len(idx['bsl_shader_defines'])} BSL defines"
    )
    print(f"SAVED: {out_json}")


if __name__ == "__main__":
    main()
