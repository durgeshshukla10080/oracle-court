"""Small static HTML report generated from the ledger export (no JS, no server needed)."""
from __future__ import annotations

from html import escape

from .config import REPORT_PATH

CSS = """
body{font:14px/1.5 system-ui,sans-serif;margin:0;background:#f4f1ea;color:#1c1917}
main{max-width:1000px;margin:0 auto;padding:32px 20px}
h1{font-size:28px;margin:0}h2{margin-top:36px;border-bottom:2px solid #1c1917;padding-bottom:4px}
table{border-collapse:collapse;width:100%;background:#fff;margin:10px 0}
th,td{border:1px solid #d6d3d1;padding:5px 8px;text-align:left;vertical-align:top;font-size:13px}
th{background:#e7e5e4}.ok{color:#166534;font-weight:600}.bad{color:#b91c1c;font-weight:600}.muted{color:#78716c}
.bar{display:inline-block;height:8px;background:#b45309;border-radius:4px;vertical-align:middle}
code{background:#e7e5e4;padding:0 4px;border-radius:3px}.note{background:#fef3c7;border:1px solid #f59e0b;padding:10px;border-radius:6px}
"""


def pct(v) -> str:
    if v is None:
        return '<span class="muted">n/a</span>'
    return f'<span class="bar" style="width:{int(v * 60)}px"></span> {v:.0%}'


def write_report(data: dict) -> None:
    run = data["run"]
    out = [f"<!doctype html><meta charset=utf-8><title>Oracle Court report</title><style>{CSS}</style><main>"]
    if not run:
        out.append("<h1>Oracle Court</h1><p>No runs yet.</p>")
        REPORT_PATH.write_text("".join(out))
        return
    out.append("<h1>Oracle Court - trust ledger</h1>")
    out.append(f"<p class=muted>Run #{run['id']} - {escape(run['started_at'])} - {run['examples']} Hypothesis examples per test, "
               f"seed {run['seed']} - environment: {escape(run['environment'] or '')} - LLM: {escape(run['llm'] or '')}</p>")
    out.append(f"<p class=note><b>Isolation caveat.</b> {escape(run['isolation_note'] or '')}</p>")
    out.append("<h2>Tasks</h2><table><tr><th>Task<th>Status<th>Strength<th>Fairness<th>Clarity<th>Cheat resistance<th>Rule coverage<th>Difficulty<th>Calibration</tr>")
    for t in data["tasks"]:
        out.append(
            f"<tr><td><b>{escape(t['task'])}</b><br><span class=muted>{escape(t['title'])}</span><td>{t['status']}"
            f"<td>{pct(t['strength'])}<br><span class=muted>initial {t['strength_initial'] if t['strength_initial'] is not None else 'n/a'}</span>"
            f"<td>{pct(t['fairness'])}<td>{pct(t['clarity'])}<td>{pct(t['cheat_resistance'])}<td>{pct(t['rule_coverage'])}"
            f"<td>{escape(t['difficulty'] or '-')}<td>{'kept' if t['kept'] else '<span class=bad>dropped</span>'} - {escape(t['calibration_note'] or '')}</tr>")
    out.append("</table>")
    for t in data["tasks"]:
        out.append(f"<h2>{escape(t['task'])}</h2>")
        rules = t["details"].get("rules", [])
        if rules:
            out.append("<table><tr><th>Rule<th>Text</tr>" + "".join(
                f"<tr><td>R{r['id']}<td>{escape(r['text'])}</tr>" for r in rules) + "</table>")
        out.append("<table><tr><th>Role<th>Candidate<th>Origin<th>Target<th>Outcome<th>Verdict<th>Failing rules<th>Note</tr>")
        for c in t["candidates"]:
            cls = "ok" if c["verdict"] in ("ok", "info") else "bad"
            note = "equivalent mutant" if c["equivalent"] else escape((c["description"] or "")[:80])
            out.append(f"<tr><td>{c['role']}<td><code>{escape(c['name'])}</code><td>{c['origin']}<td>{'R%s' % c['target_rule'] if c['target_rule'] else '-'}"
                       f"<td>{c['outcome']}<td class={cls}>{c['verdict']}<td>{', '.join('R%d' % r for r in c['failing_rules']) or '-'}<td>{note}</tr>")
        out.append("</table>")
        if t["repairs"]:
            out.append("<p><b>Repair log</b></p><table><tr><th>Kind<th>Target<th>Rule<th>Action<th>Status<th>Detail</tr>")
            for r in t["repairs"]:
                out.append(f"<tr><td>{r['kind']}<td><code>{escape(r['target'] or '')}</code><td>{'R%s' % r['rule'] if r['rule'] else '-'}"
                           f"<td>{r['action']}<td>{r['status']}<td>{escape((r['detail'] or '')[:300])}</tr>")
            out.append("</table>")
    out.append("</main>")
    REPORT_PATH.write_text("".join(out))
