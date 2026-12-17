#!/usr/bin/env python3
"""Recheck step 0: which sections changed between two manuscript versions (incremental recheck, O5).

Usage:
  diff_sections.py --old review_prev/ms --new review/ms [--findings review_prev/adjudicated.jsonl]
                   [--out review/verify/section_diff.json]

Matches sections by normalised title (then by identical hash for renamed ones) and compares sections.json hashes.
Status per new section: unchanged | changed | added | renamed; old sections with no match: removed.
With --findings, sections that hold unresolved findings (status open or pending; located by quote, else by heading)
are listed and the plan is built: `rerun_sections` = changed + added + sections with unresolved findings; R7 always
reads the whole manuscript; `per_lens` lists the sections each original lens should re-read.
Exit 1 on bad input.
"""
import argparse, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import intake
from relocate_findings import heading_of, key


def match_sections(old, new):
    used, pairs = set(), {}
    for n in new:
        for o in old:
            if o["id"] not in used and key(o["title"]) == key(n["title"]):
                pairs[n["id"]] = o
                used.add(o["id"])
                break
    for n in new:  # renamed: identical content hash
        if n["id"] not in pairs:
            for o in old:
                if o["id"] not in used and o["sha256"] == n["sha256"]:
                    pairs[n["id"]] = o
                    used.add(o["id"])
                    break
    return pairs, [o for o in old if o["id"] not in used]


def section_for(item, old_corpus, old_secs):
    q = (item.get("quote") or "").strip()
    if q and old_corpus:
        hits = old_corpus.find(q)
        if hits:
            s = old_corpus.section_of(hits[0])
            if s:
                return s
    _, title = heading_of(item.get("location", ""))
    k = key(title)
    for s in old_secs:
        if k and key(s["title"]) == k:
            return s
    return None


def diff(old_dir, new_dir, findings=()):
    old, new = intake.load_sections(old_dir), intake.load_sections(new_dir)
    pairs, removed = match_sections(old, new)
    status = {}
    for n in new:
        o = pairs.get(n["id"])
        status[n["id"]] = "added" if o is None else ("renamed" if key(o["title"]) != key(n["title"]) else
                                                      ("unchanged" if o["sha256"] == n["sha256"] else "changed"))
        if status[n["id"]] == "renamed" and o["sha256"] != n["sha256"]:
            status[n["id"]] = "changed"
    old_to_new = {o["id"]: nid for nid, o in pairs.items()}
    oc = intake.Corpus(old_dir) if findings else None
    holders, per_lens = set(), {}
    for it in findings:
        if it.get("status", "open") not in ("open", "pending"):
            continue
        s = section_for(it, oc, old)
        if s and s["id"] in old_to_new:
            holders.add(old_to_new[s["id"]])
            per_lens.setdefault(it.get("lens") or str(it.get("id", "")).split("-")[0], set()).add(old_to_new[s["id"]])
    changed = {i for i, s in status.items() if s in ("changed", "added", "renamed")}
    rerun = sorted(changed | holders)
    per = {l: sorted(changed | v) for l, v in per_lens.items()}
    return {"status": status, "removed": [o["title"] for o in removed], "changed": sorted(changed),
            "unresolved_holders": sorted(holders), "rerun_sections": rerun,
            "rerun_files": [n["file"] for n in new if n["id"] in rerun],
            "per_lens": per, "r7": "whole manuscript", "unchanged": sorted(set(status) - set(rerun))}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--findings")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        fnd = [json.loads(l) for l in Path(a.findings).read_text(encoding="utf-8").splitlines() if l.strip()] if a.findings else []
        res = diff(a.old, a.new, fnd)
        if a.out:
            Path(a.out).parent.mkdir(parents=True, exist_ok=True)
            Path(a.out).write_text(json.dumps(res, indent=2), encoding="utf-8")
    except (OSError, ValueError, KeyError) as e:
        print(f"diff_sections error: {e}", file=sys.stderr)
        return 1
    print(f"sections: {len(res['status'])} new; changed/added {len(res['changed'])}, removed {len(res['removed'])}, "
          f"holding unresolved findings {len(res['unresolved_holders'])}; re-run on {len(res['rerun_sections'])}, R7 on all")
    return 0


if __name__ == "__main__":
    sys.exit(main())
