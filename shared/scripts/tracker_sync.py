#!/usr/bin/env python3
"""Co-author action board: export the tracker as CSV, merge co-authors' edits back, list claimed fixes.

Usage:
  tracker_sync.py export --items adjudicated.jsonl --out out/action_tracker.csv [--keep previous.csv] [--no-quotes]
  tracker_sync.py import <edited.csv> --into out/action_tracker.csv [--out merged.csv]
  tracker_sync.py claims <tracker.csv> [--out author_claims/tracker_done.md]

export: one row per finding (locked items included, priority blank). Columns: id, priority, severity, fix_cost,
depends_on, finding_status, section, location, quote, problem, action, author_decision, reason, done, owner,
status, due, note. `finding_status` is the finding's scoring status (open|locked|pending|declined); `status` is the
co-author's working status (todo|in-progress|done|blocked|declined), blank at export. --keep carries owner/status/due/
note/author_decision/reason/done over from an earlier tracker by id. --no-quotes leaves out the `quote` column (verbatim
manuscript text): use it for any board that will be uploaded to a cloud sheet (Google Sheets, OneDrive Excel), so
verbatim quotes stay on the author's machine; location and id still identify each item. `problem` and `action` are the
reviewers' own words but may paraphrase the manuscript: read the file before uploading it. Cells starting with =, +, -
or @ are prefixed with an apostrophe so spreadsheets do not run them as formulas.
import: merges ONLY owner, status, due, note, author_decision, reason, done from the edited file into the master by id.
Finding text columns are never changed; rows whose id is unknown, or edits to protected columns, are reported.
claims: lists rows with status=done (or done=yes) as the authors' claims for the recheck (evidence is checked there).
Also usable for a Pathfinder roadmap CSV (needs an `id` column). Exit 1 on error, 3 if import found unknown ids.
"""
import argparse, csv, json, sys
from pathlib import Path

COLS = ["id", "priority", "severity", "fix_cost", "depends_on", "finding_status", "section", "location", "quote",
        "problem", "action", "author_decision", "reason", "done", "owner", "status", "due", "note"]
EDITABLE = ["owner", "status", "due", "note", "author_decision", "reason", "done"]
STATUS_OK = {"", "todo", "in-progress", "done", "blocked", "declined"}
SEV_ORDER = {"Critical": 0, "Major": 1, "Moderate": 2, "Minor": 3}


def read_csv(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        r = csv.DictReader(f)
        return list(r), (r.fieldnames or [])


def write_csv(p, rows, cols):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows([{k: safe_cell(v) for k, v in r.items()} for r in rows])


def safe_cell(v):
    """Stop spreadsheets reading a cell as a formula (CSV injection): prefix =, +, -, @ with an apostrophe."""
    s = "" if v is None else str(v)
    return "'" + s if s[:1] in ("=", "+", "-", "@", "\t", "\r") else s


def export(items_path, out, keep=None, no_quotes=False):
    items = [json.loads(l) for l in Path(items_path).read_text(encoding="utf-8").splitlines() if l.strip()]
    prev = {r["id"]: r for r in read_csv(keep)[0]} if keep and Path(keep).exists() else {}
    rows = []
    for it in items:
        loc = it.get("location", "")
        r = {"id": it.get("id", ""), "priority": it.get("priority", "") if it.get("status") != "locked" else "",
             "severity": it.get("severity", ""), "fix_cost": it.get("fix_cost", ""), "depends_on": it.get("depends_on", ""),
             "finding_status": it.get("status", ""), "section": it.get("section") or loc.split(";")[0],
             "location": loc, "quote": it.get("quote", ""), "problem": it.get("issue", ""), "action": it.get("action", ""),
             "author_decision": "", "reason": "", "done": "no", "owner": "", "status": "", "due": "", "note": ""}
        for k in EDITABLE:
            if prev.get(r["id"], {}).get(k):
                r[k] = prev[r["id"]][k]
        rows.append(r)
    rows.sort(key=lambda r: (r["priority"] or "Z", SEV_ORDER.get(r["severity"], 9), r["id"]))
    write_csv(out, rows, [c for c in COLS if not (no_quotes and c == "quote")])
    return len(rows)


def merge(edited, master, out=None):
    ed, edcols = read_csv(edited)
    ms, mcols = read_csv(master)
    by = {r["id"]: r for r in ms}
    changed, unknown, warn = 0, [], []
    for e in ed:
        r = by.get(e.get("id", ""))
        if r is None:
            unknown.append(e.get("id", "?"))
            continue
        for k in EDITABLE:
            if k in e and (e[k] or "") != (r.get(k) or ""):
                if k == "status" and e[k] not in STATUS_OK:
                    warn.append(f"{r['id']}: unusual status {e[k]!r}")
                r[k] = e[k]
                changed += 1
        for k in set(mcols) - set(EDITABLE) - {"id"}:
            if k in e and (e[k] or "").strip() != (r.get(k) or "").strip():
                warn.append(f"{r['id']}: edit to protected column {k!r} ignored")
    write_csv(out or master, ms, mcols)
    return changed, unknown, warn


def claims(tracker, out=None):
    rows, _ = read_csv(tracker)
    done = [r for r in rows if (r.get("status") or "").lower() == "done" or (r.get("done") or "").lower() in ("yes", "y", "true")]
    md = ["# Co-author claims from the action tracker (claims only; the recheck verifies each against the text)", "",
          "| id | owner | note |", "|---|---|---|"] + [f"| {r['id']} | {r.get('owner','')} | {r.get('note','')} |" for r in done]
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text("\n".join(md) + "\n", encoding="utf-8")
    return done, md


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("export"); s.add_argument("--items", required=True); s.add_argument("--out", required=True); s.add_argument("--keep")
    s.add_argument("--no-quotes", action="store_true", help="omit verbatim manuscript quotes (for cloud sheets)")
    s = sp.add_parser("import"); s.add_argument("edited"); s.add_argument("--into", required=True); s.add_argument("--out")
    s = sp.add_parser("claims"); s.add_argument("tracker"); s.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "export":
            print(f"exported {export(a.items, a.out, a.keep, a.no_quotes)} rows -> {a.out}")
        elif a.cmd == "import":
            ch, unk, warn = merge(a.edited, a.into, a.out)
            print(f"merged {ch} field edits into {a.out or a.into}")
            for w in warn:
                print("warning:", w)
            if unk:
                print("unknown ids (not merged):", ", ".join(unk), file=sys.stderr)
                return 3
        else:
            done, md = claims(a.tracker, a.out)
            print("\n".join(md))
        return 0
    except (OSError, KeyError, ValueError, csv.Error) as e:
        print(f"tracker_sync error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
