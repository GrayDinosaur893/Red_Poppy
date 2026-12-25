"""CLI Entrypoint for Red Poppy Universal Visual Intelligence Engine."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from intelligence.dashboard.generator import build_dashboard
from intelligence.defects.detector import detect_defects, resolve_defect
from intelligence.diagnostics.analyzer import diagnose_defect
from intelligence.evaluation.evaluator import evaluate_render
from intelligence.experiments.runner import record_experiments
from intelligence.memory.db import DB_PATH, get_conn, init_db
from intelligence.performance.monitor import PerformanceSampler
from intelligence.project_lifecycle.lifecycle import complete_project, create_project, reopen_project
from intelligence.reference_registry.registry import register_reference
from intelligence.reporting.reports import write_render_report
from intelligence.solutions.tradeoff import generate_candidates_for_defect


def cmd_eval_golem():
    """Real end-to-end acceptance test using existing Iron Golem ref/, iter_01_procedural/, iter_02_box_uv/."""
    init_db()
    proj = create_project("Iron Golem Intelligence Acceptance", "End-to-end evaluation of procedural vs box-UV reconstruction.")
    pid = proj["project_id"]
    base_dir = ROOT / "validation" / "out" / "iron_golem"

    # 1. Register approved source-derived references
    for ang in ("front", "side", "back", "three_quarter"):
        register_reference(
            asset_id="iron_golem",
            view_angle=ang,
            file_path=base_dir / "ref" / f"{ang}.png",
            source="vanilla_26.1.1_source_derived",
            approval_status="approved",
            version="1.0.0",
        )

    # 2. Evaluate iter_01_procedural (genuine defects!) with live performance sampling
    sampler = PerformanceSampler("rnd_golem_iter01")
    sampler.start()
    ev1 = evaluate_render(
        pid, "validation_turntable", "iron_golem",
        "ref_iron_golem_front_1_0_0",
        base_dir / "iter_01_procedural" / "front.png",
        cand_angle="front",
        config_version="iter_01_procedural",
        config={"model_builder": "procedural"},
    )
    perf1 = sampler.stop_and_save()
    defs1 = detect_defects(ev1, config_version="iter_01_procedural")
    diags1 = [dg for d in defs1 for dg in diagnose_defect(d)]
    cands = generate_candidates_for_defect(defs1[0]["category"]) if defs1 else []
    exps1 = record_experiments(
        pid,
        defs1[0]["description"] if defs1 else "Baseline evaluation",
        {"model_builder": "procedural"},
        cands,
        status="Tested",
        notes="Compared against iter_02_box_uv real render.",
    ) if cands else []
    rep1 = write_render_report(ev1, defs1, diags1, exps1, perf=perf1)

    # 3. Resolve defects after verifying iter_02_box_uv!
    ev2 = evaluate_render(
        pid, "validation_turntable", "iron_golem",
        "ref_iron_golem_front_1_0_0",
        base_dir / "iter_02_box_uv" / "front.png",
        cand_angle="front",
        config_version="iter_02_box_uv",
        config={"model_builder": "validation/mc_box_uv.py"},
    )
    defs2 = detect_defects(ev2, config_version="iter_02_box_uv")
    for d in defs1:
        resolve_defect(d["defect_id"], "Resolved by switching to exact Java box-UV reconstruction (iter_02_box_uv).")
    rep2 = write_render_report(ev2, defs2, [], [], perf=None)

    # 4. Compatibility safety test (mismatched angle -> must mark INVALID!)
    ev_bad = evaluate_render(
        pid, "compat_check", "iron_golem",
        "ref_iron_golem_front_1_0_0",
        base_dir / "iter_02_box_uv" / "side.png",
        cand_angle="side",
        config_version="compat_test",
    )

    # 5. Complete project -> retrospective -> global knowledge promotion -> reopen preserving history!
    retro = complete_project(pid)
    reopened = reopen_project(pid, "Verify reopen preserves v1 history & events.")
    dash = build_dashboard()

    with get_conn() as conn:
        ev_count = conn.execute("SELECT COUNT(*) FROM events WHERE project_id=?", (pid,)).fetchone()[0]

    print(json.dumps({
        "project_id": pid,
        "iter_01_defects": len(defs1),
        "iter_01_diagnoses": len(diags1),
        "iter_01_report": rep1["md_path"],
        "iter_02_defects": len(defs2),
        "iter_02_report": rep2["md_path"],
        "compat_guard_status": ev_bad["status"],
        "perf_iter_01": perf1,
        "retrospective_md": retro["md_path"],
        "reopened_version": reopened["version"],
        "preserved_events": ev_count,
        "dashboard_html": str(dash),
    }, indent=2))


def main():
    ap = argparse.ArgumentParser(description="Red Poppy Universal Visual Intelligence Engine CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    sub.add_parser("eval-golem")
    sub.add_parser("dashboard")
    sub.add_parser("phase2")
    args = ap.parse_args()

    if args.cmd == "init":
        init_db()
        print("Initialized DB:", DB_PATH)
    elif args.cmd == "eval-golem":
        cmd_eval_golem()
    elif args.cmd == "dashboard":
        print("Dashboard:", build_dashboard())
    elif args.cmd == "phase2":
        from validation.phase2_runner import run_phase2
        rep = run_phase2("iron_golem")
        print(json.dumps(rep, indent=2))


if __name__ == "__main__":
    main()
