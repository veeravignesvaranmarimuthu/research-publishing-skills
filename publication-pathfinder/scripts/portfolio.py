#!/usr/bin/env python3
"""Portfolio status for several papers from one thesis or project (standard library only).

Usage: python portfolio.py pub_portfolio/portfolio.csv [--need 2] [--html pub_portfolio/dashboard.html]
                           [--overlap pub/readiness/overlap.md] [--today YYYY-MM-DD]
       python portfolio.py --template pub_portfolio/portfolio.csv   (writes an empty template)
Columns: id,title,article_type,core_question,data_source,target_journal,cascade,status,submitted,decision,deadline,counts_for
--html writes a static, self-contained dashboard (no network, no scripts): status per paper, deadlines,
same-journal clashes, similar-question warnings and, with --overlap, the text-overlap report from overlap_check.py.
"""
import argparse
import csv
import datetime
import html
import sys
from pathlib import Path

COLS = "id,title,article_type,core_question,data_source,target_journal,cascade,status,submitted,decision,deadline,counts_for".split(",")
ACTIVE = {"submitted", "under review", "revise", "resubmitted"}
DONE = {"accepted", "published"}
ORDER = ["planned", "drafting", "internal review", "ready", "submitted", "under review", "revise",
         "resubmitted", "accepted", "published", "rejected"]


def analyse(rows, today, need=0):
    """Return dict: warnings, deadlines [(date,id,status,days)], by_status, done, need."""
    warn, by_j = [], {}
    for r in rows:
        st = (r.get("status") or "").strip().lower()
        if st in ACTIVE and r.get("target_journal"):
            by_j.setdefault(r["target_journal"].strip().lower(), []).append(r["id"])
        if not (r.get("core_question") or "").strip():
            warn.append(f"{r['id']}: no core question written; check it is distinct from the others")
    for j, ids in by_j.items():
        if len(ids) > 1:
            warn.append(f"{', '.join(ids)} are with the same journal ({j}) at the same time")
    qs = [(r["id"], set((r.get("core_question") or "").lower().split())) for r in rows]
    for i in range(len(qs)):
        for k in range(i + 1, len(qs)):
            x, y = qs[i][1], qs[k][1]
            if len(x) > 5 and len(y) > 5 and len(x & y) / len(x | y) > 0.6:
                warn.append(f"{qs[i][0]} and {qs[k][0]} have very similar core questions (salami-slicing risk)")
    dl = []
    for r in rows:
        try:
            d = datetime.date.fromisoformat((r.get("deadline") or "").strip())
        except ValueError:
            continue
        if (r.get("status") or "").strip().lower() not in DONE:
            dl.append((d, r["id"], r.get("status", ""), (d - today).days))
    dl.sort()
    by_status = {st: [r["id"] for r in rows if (r.get("status") or "").strip().lower() == st] for st in ORDER}
    done = [r for r in rows if (r.get("status") or "").strip().lower() in DONE]
    return {"warnings": warn, "deadlines": dl, "by_status": {k: v for k, v in by_status.items() if v},
            "done": len(done), "need": need, "n": len(rows)}


def render_text(info):
    out = [f"Portfolio: {info['n']} papers; accepted or published: {info['done']}"
           + (f" of {info['need']} required" if info["need"] else "")]
    out += [f"  {st}: {', '.join(ids)}" for st, ids in info["by_status"].items()]
    out += [f"Deadline: {i} ({st}) by {d} - {days} days" for d, i, st, days in info["deadlines"][:3]]
    out += ["WARNING: " + w for w in info["warnings"]]
    return "\n".join(out)


CSS = ("body{font:14px/1.45 system-ui,sans-serif;margin:24px;max-width:1100px;color:#1a1a1a}"
       "h1{font-size:20px}h2{font-size:16px;margin-top:26px}table{border-collapse:collapse;width:100%}"
       "th,td{border:1px solid #ccc;padding:5px 8px;text-align:left;vertical-align:top}th{background:#f2f2f2}"
       ".warn{background:#fff3cd;border:1px solid #e0b400;padding:6px 10px;margin:4px 0}"
       ".over{color:#a00;font-weight:600}.ok{color:#066}.muted{color:#666}"
       ".s-accepted,.s-published{background:#e3f4e3}.s-rejected{background:#f8e0e0}"
       ".s-submitted,.s-under-review,.s-revise,.s-resubmitted{background:#e6eefb}")


def render_html(rows, info, today, overlap_text=""):
    e = html.escape
    h = ["<!doctype html><html lang='en'><head><meta charset='utf-8'><title>Publication portfolio</title>",
         f"<style>{CSS}</style></head><body>", "<h1>Publication portfolio dashboard</h1>",
         f"<p class='muted'>Generated {today.isoformat()} by portfolio.py. Static page, no network. "
         "Status is what the author recorded; scores and warnings are prompts to check, not verdicts.</p>"]
    prog = f"{info['done']} of {info['need']} required papers accepted or published" if info["need"] else f"{info['done']} accepted or published"
    h.append(f"<p><b>Progress:</b> {e(prog)} ({info['n']} papers in the portfolio).</p>")
    h.append("<h2>Warnings</h2>")
    if info["warnings"]:
        h += [f"<div class='warn'>{e(w)}</div>" for w in info["warnings"]]
    else:
        h.append("<p class='ok'>No same-journal clashes or similar core questions found.</p>")
    if overlap_text:
        h += ["<h2>Text overlap report</h2>", f"<pre>{e(overlap_text[:6000])}</pre>"]
    h.append("<h2>Deadlines</h2>")
    if info["deadlines"]:
        h.append("<table><tr><th>Date</th><th>Paper</th><th>Status</th><th>Days</th></tr>")
        for d, i, st, days in info["deadlines"]:
            cls = " class='over'" if days < 0 else ""
            lab = f"overdue by {-days}" if days < 0 else str(days)
            h.append(f"<tr><td>{d}</td><td>{e(i)}</td><td>{e(st)}</td><td{cls}>{lab}</td></tr>")
        h.append("</table>")
    else:
        h.append("<p class='muted'>No deadlines recorded.</p>")
    h.append("<h2>Papers</h2><table><tr>" + "".join(f"<th>{e(c)}</th>" for c in
             ["id", "title", "article_type", "target_journal", "cascade", "status", "submitted", "decision", "deadline", "counts_for"]) + "</tr>")
    for r in rows:
        st = (r.get("status") or "").strip().lower().replace(" ", "-")
        h.append(f"<tr class='s-{e(st)}'>" + "".join(f"<td>{e(r.get(c) or '')}</td>" for c in
                 ["id", "title", "article_type", "target_journal", "cascade", "status", "submitted", "decision", "deadline", "counts_for"]) + "</tr>")
    h.append("</table><h2>Core questions</h2><table><tr><th>id</th><th>core_question</th></tr>")
    h += [f"<tr><td>{e(r['id'])}</td><td>{e(r.get('core_question') or '')}</td></tr>" for r in rows]
    h.append("</table></body></html>")
    return "\n".join(h)


def main(argv=None, today=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--template", action="store_true")
    ap.add_argument("--need", type=int, default=0, help="papers the institution requires")
    ap.add_argument("--html", help="write a static HTML dashboard to this path")
    ap.add_argument("--overlap", help="overlap_check.py report to embed in the dashboard")
    ap.add_argument("--today", help="override today's date (YYYY-MM-DD), for tests")
    a = ap.parse_args(argv)
    today = today or (datetime.date.fromisoformat(a.today) if a.today else datetime.date.today())
    p = Path(a.csv)
    if a.template:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(",".join(COLS) + "\n", encoding="utf8")
        print("template written:", p)
        return 0
    with p.open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    info = analyse(rows, today, a.need)
    print(render_text(info))
    if a.html:
        ov = Path(a.overlap).read_text(encoding="utf8") if a.overlap and Path(a.overlap).exists() else ""
        Path(a.html).parent.mkdir(parents=True, exist_ok=True)
        Path(a.html).write_text(render_html(rows, info, today, ov), encoding="utf8")
        print("dashboard written:", a.html)
    return 0


if __name__ == "__main__":
    sys.exit(main())
