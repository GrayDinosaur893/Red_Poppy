"""Offline-Friendly Visual Dashboard Generator (100% real SQLite data, zero fabricated values)."""
import html
import json
import os
from pathlib import Path

from intelligence.memory.db import DATA_DIR, DB_PATH, get_conn, init_db


def _rel(p: str | None, base: Path) -> str:
    if not p:
        return ""
    try:
        return os.path.relpath(p, base).replace("\\", "/")
    except ValueError:
        return str(p)


def build_dashboard(db_path: Path = DB_PATH, out_html: Path | None = None) -> Path:
    init_db(db_path)
    out = out_html or (DATA_DIR / "dashboard.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    with get_conn(db_path) as conn:
        projects = [dict(r) for r in conn.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()]
        refs = [dict(r) for r in conn.execute("SELECT * FROM reference_registry ORDER BY ref_id").fetchall()]
        renders = [dict(r) for r in conn.execute("SELECT * FROM renders ORDER BY created_at DESC").fetchall()]
        defects = [dict(r) for r in conn.execute("SELECT * FROM defects ORDER BY created_at DESC").fetchall()]
        exps = [dict(r) for r in conn.execute("SELECT * FROM experiments ORDER BY created_at DESC").fetchall()]
        knowledge = [dict(r) for r in conn.execute("SELECT * FROM global_knowledge ORDER BY success_count DESC").fetchall()]

    n_active = sum(1 for p in projects if p["status"] == "ACTIVE")
    n_done = sum(1 for p in projects if p["status"] == "COMPLETED")
    n_open_def = sum(1 for d in defects if d["status"] != "resolved")
    n_res_def = sum(1 for d in defects if d["status"] == "resolved")

    # Build real SVG bar chart for render IoU/SSIM/Color
    bar_rows = []
    for r in renders[:12]:
        m = json.loads(r["metrics_json"] or "{}")
        if "geometry" not in m:
            continue
        iou = m["geometry"]["silhouette_iou"] * 100
        ss = m["appearance"]["ssim"] * 100
        cs = m["texture"]["color_sim"] * 100
        bar_rows.append(f"""
        <tr>
          <td><code>{html.escape(r['render_id'][-8:])}</code></td>
          <td>{html.escape(r['asset_id'] or '')}</td>
          <td><div class="bar"><span style="width:{iou:.1f}%;background:#38bdf8"></span></div> {iou:.1f}%</td>
          <td><div class="bar"><span style="width:{ss:.1f}%;background:#4ade80"></span></div> {ss:.1f}%</td>
          <td><div class="bar"><span style="width:{cs:.1f}%;background:#f59e0b"></span></div> {cs:.1f}%</td>
          <td><span class="pill {r['compatibility_status'].lower()}">{r['compatibility_status']}</span></td>
          <td>{f'<a href="{_rel(r["comparison_image_path"], out.parent)}">Diff</a>' if r['comparison_image_path'] else '—'}</td>
        </tr>""")

    proj_rows = "\n".join(
        f"<tr><td><code>{html.escape(p['project_id'])}</code></td><td>{html.escape(p['name'])}</td>"
        f"<td><span class='pill {p['status'].lower()}'>{p['status']}</span></td><td>v{p['version']}</td>"
        f"<td>{html.escape(p['created_at'])}</td></tr>"
        for p in projects
    )
    def_rows = "\n".join(
        f"<tr><td><span class='pill {d['severity'].lower()}'>{d['severity']}</span></td>"
        f"<td><code>{html.escape(d['category'])}</code></td>"
        f"<td>{html.escape(d['description'])}</td>"
        f"<td>{html.escape(d['status'])}</td></tr>"
        for d in defects[:20]
    )
    exp_rows = "\n".join(
        f"<tr><td><strong>{html.escape(e['candidate_name'])}</strong></td>"
        f"<td>{html.escape(e['problem'])}</td>"
        f"<td>{e['quality_delta']:+.2f}</td>"
        f"<td>{e['render_time_delta_pct']:+.1f}%</td>"
        f"<td>{e['vram_delta_mb']:+.0f} MiB</td>"
        f"<td>{'YES' if e['pareto_optimal'] else 'no'}</td></tr>"
        for e in exps[:20]
    )
    know_rows = "\n".join(
        f"<tr><td><code>{html.escape(k['pattern_key'])}</code></td>"
        f"<td>{html.escape(k['recommended_solution'])}</td>"
        f"<td><span class='pill approved'>{html.escape(k['confidence_status'])}</span></td>"
        f"<td>{k['success_count']}</td></tr>"
        for k in knowledge
    )

    # First available comparison image preview
    preview_img = next((_rel(r["comparison_image_path"], out.parent) for r in renders if r.get("comparison_image_path")), None)
    preview_html = f'<img src="{preview_img}" style="width:100%;border-radius:8px;border:1px solid #2b303a;" alt="Comparison">' if preview_img else '<p style="color:#94a3b8">No visual comparison evidence recorded yet.</p>'

    doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Red Poppy — Visual Intelligence Dashboard</title>
<style>
  body {{ margin:0; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; background:#0f1115; color:#e5e7eb; }}
  header {{ padding:20px 28px; border-bottom:1px solid #232732; display:flex; justify-content:space-between; align-items:center; }}
  header h1 {{ margin:0; font-size:20px; letter-spacing:0.3px; }}
  header span {{ color:#94a3b8; font-size:13px; }}
  main {{ max-width:1200px; margin:0 auto; padding:24px 28px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(4,1fr); gap:14px; margin-bottom:24px; }}
  .card {{ background:#161920; border:1px solid #232732; border-radius:10px; padding:16px; }}
  .kpi-num {{ font-size:28px; font-weight:700; margin-top:4px; }}
  .kpi-lbl {{ color:#94a3b8; font-size:12px; text-transform:uppercase; letter-spacing:0.6px; }}
  h2 {{ font-size:15px; margin:24px 0 10px; color:#cbd5e1; }}
  table {{ width:100%; border-collapse:collapse; background:#161920; border:1px solid #232732; border-radius:10px; overflow:hidden; font-size:13px; }}
  th, td {{ padding:10px 12px; text-align:left; border-bottom:1px solid #20242e; }}
  th {{ background:#1b1f28; color:#94a3b8; font-weight:600; }}
  code {{ background:#222734; padding:2px 6px; border-radius:4px; font-size:12px; color:#93c5fd; }}
  .bar {{ display:inline-block; width:80px; height:8px; background:#242936; border-radius:4px; overflow:hidden; vertical-align:middle; margin-right:6px; }}
  .bar span {{ display:block; height:100%; }}
  .pill {{ padding:2px 8px; border-radius:99px; font-size:11px; font-weight:600; background:#262b38; }}
  .pill.completed, .pill.approved, .pill.compatible {{ background:#143524; color:#4ade80; }}
  .pill.active {{ background:#132f4c; color:#38bdf8; }}
  .pill.critical, .pill.high, .pill.incompatible {{ background:#3f181c; color:#f87171; }}
  .pill.medium {{ background:#3d2c12; color:#fbbf24; }}
  a {{ color:#38bdf8; text-decoration:none; }}
</style>
</head>
<body>
<header>
  <h1>Red Poppy — Visual Intelligence Engine</h1>
  <span>Offline Dashboard · 100% Recorded SQLite Telemetry</span>
</header>
<main>
  <section class="kpis">
    <div class="card"><div class="kpi-lbl">Projects (Active / Done)</div><div class="kpi-num">{len(projects)} <small style="font-size:14px;color:#94a3b8">({n_active}/{n_done})</small></div></div>
    <div class="card"><div class="kpi-lbl">Evaluated Renders</div><div class="kpi-num">{len(renders)}</div></div>
    <div class="card"><div class="kpi-lbl">Defects (Open / Resolved)</div><div class="kpi-num">{n_open_def} <small style="font-size:14px;color:#4ade80">/ {n_res_def}</small></div></div>
    <div class="card"><div class="kpi-lbl">Global Knowledge Patterns</div><div class="kpi-num">{len(knowledge)}</div></div>
  </section>

  <h2>Latest Visual Comparison Evidence</h2>
  <div class="card">{preview_html}</div>

  <h2>Quality Metrics (IoU / SSIM / Color)</h2>
  <table><thead><tr><th>Render</th><th>Asset</th><th>Silhouette IoU</th><th>SSIM</th><th>Color Sim</th><th>Compat</th><th>Evidence</th></tr></thead><tbody>{''.join(bar_rows) or '<tr><td colspan="7">No renders yet.</td></tr>'}</tbody></table>

  <h2>Projects & Lifecycle</h2>
  <table><thead><tr><th>ID</th><th>Name</th><th>Status</th><th>Version</th><th>Created</th></tr></thead><tbody>{proj_rows or '<tr><td colspan="5">No projects yet.</td></tr>'}</tbody></table>

  <h2>Defect Explorer</h2>
  <table><thead><tr><th>Severity</th><th>Category</th><th>Description</th><th>Status</th></tr></thead><tbody>{def_rows or '<tr><td colspan="4">No defects recorded.</td></tr>'}</tbody></table>

  <h2>Solution & Experiment Trade-Offs (Pareto)</h2>
  <table><thead><tr><th>Candidate</th><th>Problem</th><th>Quality Δ</th><th>Time Δ</th><th>VRAM Δ</th><th>Pareto</th></tr></thead><tbody>{exp_rows or '<tr><td colspan="6">No experiments yet.</td></tr>'}</tbody></table>

  <h2>Global Reusable Knowledge</h2>
  <table><thead><tr><th>Pattern Key</th><th>Recommended Solution</th><th>Confidence</th><th>Successes</th></tr></thead><tbody>{know_rows or '<tr><td colspan="4">No global knowledge yet.</td></tr>'}</tbody></table>
</main>
</body>
</html>"""
    out.write_text(doc, encoding="utf8")
    return out
