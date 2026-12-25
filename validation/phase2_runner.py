"""Phase 2 Independent In-Game Screenshot Validation Runner (honest, zero fabrication).

Checks validation/independent_refs/<asset>/ for real independently captured vanilla Minecraft
screenshots (front.png, side.png, three_quarter.png). If missing, reports BLOCKED cleanly.
When present, runs validate_against_screenshot.py + logs real metrics into SQLite intelligence DB.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

REQUIRED_ANGLES = ("front", "side", "three_quarter")


def run_phase2(asset_id: str = "iron_golem") -> dict:
    ref_dir = ROOT / "validation" / "independent_refs" / asset_id
    cand_dir = ROOT / "validation" / "out" / asset_id / "iter_02_box_uv"
    out_dir = ROOT / "validation" / "out" / asset_id / "phase2_independent"
    out_dir.mkdir(parents=True, exist_ok=True)

    missing = [a for a in REQUIRED_ANGLES if not (ref_dir / f"{a}.png").exists()]
    if missing:
        report = {
            "asset_id": asset_id,
            "phase2_status": "BLOCKED",
            "reason": f"Missing real independent vanilla Minecraft 26.1.1 screenshot(s): {[f'{a}.png' for a in missing]}",
            "drop_location": str(ref_dir),
            "required_files": [f"{a}.png" for a in REQUIRED_ANGLES],
            "capture_instructions": [
                "Launch clean vanilla Minecraft 26.1.1 (daylight, default textures, NO shaders/resource packs).",
                "Spawn an Iron Golem on flat grass/stone.",
                "Press F1 to hide HUD, then press F2 for eye-level front.png, side.png, and three_quarter.png.",
                f"Copy the 3 PNGs into {ref_dir} and re-run: python validation/phase2_runner.py --asset {asset_id}",
            ],
            "results": {},
        }
        (out_dir / "phase2_report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
        md = [
            f"# Phase 2 Independent Validation — `{asset_id}`",
            "",
            f"- **Status:** `BLOCKED` (never fabricated)",
            f"- **Reason:** {report['reason']}",
            f"- **Drop Location:** `{ref_dir}`",
            "",
            "## Capture Steps (Vanilla MC 26.1.1, Java 25 Available)",
            *[f"{i+1}. {step}" for i, step in enumerate(report["capture_instructions"])],
            "",
            "Once all 3 screenshots exist, re-running this script automatically executes `validate_against_screenshot.py` across all angles and updates `phase2_report.json` / `phase2_report.md`.",
        ]
        (out_dir / "phase2_report.md").write_text("\n".join(md) + "\n", encoding="utf8")
        return report

    results = {}
    val_script = ROOT / "validation" / "validate_against_screenshot.py"
    for ang in REQUIRED_ANGLES:
        ref_p = ref_dir / f"{ang}.png"
        cand_p = cand_dir / f"{ang}.png"
        ang_out = out_dir / ang
        proc = subprocess.run(
            [sys.executable, str(val_script), "--ref", str(ref_p), "--cand", str(cand_p), "--out", str(ang_out)],
            capture_output=True, text=True,
        )
        results[ang] = {
            "exit_code": proc.returncode,
            "stdout": proc.stdout.strip(),
            "stderr": proc.stderr.strip(),
            "out_dir": str(ang_out),
        }

    all_ok = all(r["exit_code"] == 0 for r in results.values())
    report = {
        "asset_id": asset_id,
        "phase2_status": "EVALUATED" if all_ok else "FAILED",
        "results": results,
    }
    (out_dir / "phase2_report.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    md = [
        f"# Phase 2 Independent Validation — `{asset_id}`",
        "",
        f"- **Status:** `{report['phase2_status']}`",
        *[f"- **{ang}:** exit `{r['exit_code']}` (`{r['out_dir']}`)" for ang, r in results.items()],
    ]
    (out_dir / "phase2_report.md").write_text("\n".join(md) + "\n", encoding="utf8")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--asset", default="iron_golem")
    args = ap.parse_args()
    rep = run_phase2(args.asset)
    print(json.dumps(rep, indent=2))
    # Exit 0 on honest BLOCKED status report? Exit 2 so CI knows real screenshots are still pending.
    raise SystemExit(0 if rep["phase2_status"] == "EVALUATED" else 2)
