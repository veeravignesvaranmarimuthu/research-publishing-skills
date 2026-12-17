#!/usr/bin/env python3
"""List decisions, follow-ups and deadlines that are due soon (standard library only).

Sources:
  pub/decisions.md           any line holding an ISO date (YYYY-MM-DD); the rest of the line is the item.
                             Lines marked done ("[x]", "done", "~~") are skipped. Example:
                             - [ ] 2027-01-15 chase decision, Journal X (submitted 2026-10-20)
  pub_portfolio/portfolio.csv  the `deadline` column (papers whose status is not accepted/published/rejected).
Shows overdue items and everything due within --days (default 14). Show it at the start of every invocation.

Usage: python deadlines.py [--decisions pub/decisions.md] [--portfolio pub_portfolio/portfolio.csv]
                           [--days 14] [--today YYYY-MM-DD] [--json]
Exit code is always 0 (a reminder, never a failure). Missing files are skipped.
"""
import argparse
import csv
import datetime
import json
import re
import sys
from pathlib import Path

DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})\b")
DONE_RE = re.compile(r"\[x\]|\bdone\b|~~|\bcompleted\b", re.I)
CLOSED = {"accepted", "published", "rejected"}


def from_decisions(path):
    items = []
    p = Path(path)
    if not p.exists():
        return items
    for ln in p.read_text(encoding="utf-8").splitlines():
        if DONE_RE.search(ln):
            continue
        dates = []
        for m in DATE_RE.finditer(ln):
            try:
                dates.append(datetime.date.fromisoformat(m.group(1)))
            except ValueError:
                pass
        if dates:
            # the first date is the due date; later dates are context (e.g. submitted on)
            text = re.sub(r"^[\s\-*|>\[\] ]+", "", ln).strip(" |")
            items.append({"due": dates[0], "what": text, "source": str(path)})
    return items


def from_portfolio(path):
    items = []
    p = Path(path)
    if not p.exists():
        return items
    with p.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if (r.get("status") or "").strip().lower() in CLOSED:
                continue
            try:
                d = datetime.date.fromisoformat((r.get("deadline") or "").strip())
            except ValueError:
                continue
            items.append({"due": d, "what": f"{r.get('id', '?')}: {r.get('title', '')} ({r.get('status', '')}, "
                          f"{r.get('target_journal', '') or 'no journal yet'})", "source": str(path)})
    return items


def due_within(items, today, days):
    out = []
    for it in items:
        delta = (it["due"] - today).days
        if delta <= days:
            out.append(dict(it, days=delta, overdue=delta < 0))
    return sorted(out, key=lambda x: x["due"])


def main(argv=None, today=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--decisions", default="pub/decisions.md")
    ap.add_argument("--portfolio", default="pub_portfolio/portfolio.csv")
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--today", help="override today's date (YYYY-MM-DD), for tests")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    today = today or (datetime.date.fromisoformat(a.today) if a.today else datetime.date.today())
    res = due_within(from_decisions(a.decisions) + from_portfolio(a.portfolio), today, a.days)
    if a.json:
        print(json.dumps([dict(r, due=r["due"].isoformat()) for r in res], indent=2))
        return 0
    if not res:
        print(f"Nothing due within {a.days} days.")
        return 0
    print(f"Due within {a.days} days or overdue (today {today.isoformat()}):")
    for r in res:
        tag = f"OVERDUE by {-r['days']} d" if r["overdue"] else ("today" if r["days"] == 0 else f"in {r['days']} d")
        print(f"- {r['due'].isoformat()} ({tag}): {r['what']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
