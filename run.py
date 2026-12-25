"""CLI runner for 'THE LITTLE RED POPPY' (isolated from town-story-engine)."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def find_blender() -> str:
    b = shutil.which("blender")
    if b:
        return b
    for cand in sorted(Path(r"C:\Program Files\Blender Foundation").glob("Blender */blender.exe"), reverse=True):
        return str(cand)
    raise FileNotFoundError("blender.exe not found")


def cmd_textures():
    subprocess.run([sys.executable, str(ROOT / "assets" / "textures.py")], check=True)


def cmd_step1():
    b = find_blender()
    subprocess.run([b, "--background", "--python", str(ROOT / "scenes" / "slice_step1_block.py")], check=True)


def cmd_turnaround():
    b = find_blender()
    subprocess.run([b, "--background", "--python", str(ROOT / "scenes" / "slice_step2_turnaround.py")], check=True)
    td = ROOT / "out" / "turnaround"
    sheet = td / "turnaround_sheet.png"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-i", str(td / "turnaround_front.png"),
        "-i", str(td / "turnaround_three_quarter.png"),
        "-i", str(td / "turnaround_side.png"),
        "-i", str(td / "turnaround_back.png"),
        "-filter_complex", "[0:v][1:v]hstack=inputs=2[top];[2:v][3:v]hstack=inputs=2[bot];[top][bot]vstack=inputs=2[out]",
        "-map", "[out]", "-frames:v", "1", str(sheet),
    ], check=True)
    print(f"[SHEET] saved -> {sheet}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["textures", "step1", "turnaround"])
    args = ap.parse_args()
    if args.cmd == "textures":
        cmd_textures()
    elif args.cmd == "step1":
        cmd_step1()
    elif args.cmd == "turnaround":
        cmd_turnaround()


if __name__ == "__main__":
    main()
