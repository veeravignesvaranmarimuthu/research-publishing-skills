#!/usr/bin/env python3
"""Journal vetting cache: reuse facts checked recently, re-vet only what is stale (standard library only).

File: pub_portfolio/journal_cache.jsonl (override with --cache). One JSON object per line:
  {"journal": "...", "issn": "...", "fact": "apc_usd", "value": "1500", "source": "https://...", "checked": "2026-12-16"}
Every fact must carry a source URL and the date checked (contract rule C2.2). A later line for the same
journal+fact replaces an earlier one. Facts older than --days (default 90) are stale.

Usage:
  python vet_cache.py put --journal "Gait & Posture" --issn 0966-6362 --fact apc_usd --value 3500 --source https://... [--checked 2026-12-16]
  python vet_cache.py get --journal "Gait & Posture" [--days 90] [--fact apc_usd]   # prints fresh facts as JSON lines
  python vet_cache.py stale [--days 90] [--journals pub/journals/candidates.csv]    # lists what to re-vet
Exit code of `get` is 1 when nothing fresh is cached. `stale` with --journals also lists journals with no cache at all.
Fact names used by the vetting agent: issn, publisher, oa_model, apc_usd, waivers, scopus, wos, doaj, medline, quartile,
jif, cope, peer_review, weeks_to_first_decision, verdict.
"""
import argparse
import csv
import datetime
import json
import re
import sys
from pathlib import Path

DEFAULT_CACHE = "pub_portfolio/journal_cache.jsonl"


def norm(name):
    return re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()


def key_of(rec):
    return norm(rec.get("journal", ""))


def load(path):
    """Latest record per (journal, fact)."""
    latest = {}
    p = Path(path)
    if not p.exists():
        return latest
    for ln in p.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("journal") and r.get("fact"):
            latest[(key_of(r), r["fact"])] = r
    return latest


def age_days(rec, today):
    try:
        return (today - datetime.date.fromisoformat(rec.get("checked", ""))).days
    except ValueError:
        return 10 ** 6


def put(path, rec):
    if not str(rec.get("source", "")).startswith(("http://", "https://")):
        raise ValueError("a source URL is required for every cached fact")
    rec.setdefault("checked", datetime.date.today().isoformat())
    datetime.date.fromisoformat(rec["checked"])
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def get(path, journal, days, today, fact=None):
    out = []
    k = norm(journal)
    for (j, f), r in load(path).items():
        if j == k and (fact is None or f == fact):
            r = dict(r, age_days=age_days(r, today))
            r["fresh"] = r["age_days"] <= days
            out.append(r)
    return sorted(out, key=lambda r: r["fact"])


def stale(path, days, today, journals=None):
    """Return [(journal, fact_or_None, age_days_or_None)] for stale facts and, if journals given, uncached journals."""
    res, seen = [], set()
    for (j, f), r in sorted(load(path).items()):
        seen.add(j)
        a = age_days(r, today)
        if a > days:
            res.append((r["journal"], f, a))
    for name in journals or []:
        if norm(name) not in seen:
            res.append((name, None, None))
    return res


def journals_from(path):
    p = Path(path)
    if p.suffix.lower() == ".csv":
        with p.open(encoding="utf-8") as f:
            return [r.get("journal") or r.get("name") or r.get("title") or "" for r in csv.DictReader(f)]
    return [ln.strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]


def main(argv=None, today=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["get", "put", "stale"])
    ap.add_argument("--cache", default=DEFAULT_CACHE)
    ap.add_argument("--days", type=int, default=90)
    ap.add_argument("--journal"); ap.add_argument("--issn", default="")
    ap.add_argument("--fact"); ap.add_argument("--value"); ap.add_argument("--source"); ap.add_argument("--checked")
    ap.add_argument("--journals", help="CSV (column journal) or text file, one name per line")
    a = ap.parse_args(argv)
    today = today or datetime.date.today()
    if a.cmd == "put":
        if not (a.journal and a.fact and a.value is not None and a.source):
            ap.error("put needs --journal --fact --value --source")
        rec = {"journal": a.journal, "issn": a.issn, "fact": a.fact, "value": a.value, "source": a.source}
        if a.checked:
            rec["checked"] = a.checked
        try:
            r = put(a.cache, rec)
        except ValueError as e:
            print("error:", e, file=sys.stderr)
            return 2
        print(f"cached {r['journal']} / {r['fact']} (checked {r['checked']})")
        return 0
    if a.cmd == "get":
        if not a.journal:
            ap.error("get needs --journal")
        facts = get(a.cache, a.journal, a.days, today, a.fact)
        fresh = [r for r in facts if r["fresh"]]
        for r in facts:
            print(json.dumps(r, ensure_ascii=False))
        if not fresh:
            print(f"no fresh facts for {a.journal} (within {a.days} days): vet it", file=sys.stderr)
            return 1
        return 0
    rows = stale(a.cache, a.days, today, journals_from(a.journals) if a.journals else None)
    for j, f, age in rows:
        print(f"{j}\t{f or '(not cached)'}\t{'' if age is None else str(age) + ' days old'}")
    print(f"{len(rows)} item(s) to re-vet", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
