#!/usr/bin/env python3
"""Recheck step 1: relocate each previous finding in the revised manuscript (never by old line numbers).

Usage:
  relocate_findings.py --old review_prev/adjudicated.jsonl --new-ms review/ms --out review/verify/relocation.tsv
                       [--fuzzy 0.8]

For each old finding: search its quote exactly (normalised), then fuzzily (word-window similarity >= --fuzzy), then
fall back to the section heading named in its location. Writes a TSV: old ID | old anchor | new anchor | match, where
match is `exact | fuzzy | section only | not found`. New anchors show the new section and new line numbers.
Locked/declined items are included. Exit 1 on bad input.
"""
import argparse, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import intake


def heading_of(location):
    m = re.match(r"\s*§?\s*([\d.]*)\s*(.*?)\s*(?:;|$)", location or "")
    return (m.group(1) or "").strip("."), (m.group(2) or "").strip()


def key(t):
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"^\s*\d+(\.\d+)*\.?\s*", "", t.lower())).strip()


def anchor(corpus, line):
    s = corpus.section_of(line)
    return f"§{s['number'] + ' ' if s and s.get('number') else ''}{s['title'] if s else '?'}; L{line:04d}"


def relocate(item, corpus, threshold=0.8):
    q = (item.get("quote") or "").strip()
    if q:
        hits = corpus.find(q)
        if hits:
            return anchor(corpus, hits[0]), "exact"
        r, line = corpus.fuzzy(q, threshold)
        if line:
            return anchor(corpus, line), "fuzzy"
    num, title = heading_of(item.get("location", ""))
    if title:
        k = key(title)
        for s in corpus.sections:
            if k and (key(s["title"]) == k or k in key(s["title"]) or key(s["title"]) in k and len(key(s["title"])) > 4):
                return f"§{s.get('number') + ' ' if s.get('number') else ''}{s['title']}; L{s['start_line']:04d}-L{s['end_line']:04d}", "section only"
    return "", "not found"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--old", required=True)
    ap.add_argument("--new-ms", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fuzzy", type=float, default=0.8)
    a = ap.parse_args(argv)
    try:
        items = [json.loads(l) for l in Path(a.old).read_text(encoding="utf-8").splitlines() if l.strip()]
        corpus = intake.Corpus(a.new_ms)
        rows = ["old_id\told_anchor\tnew_anchor\tmatch"]
        tally = {}
        for it in items:
            new, how = relocate(it, corpus, a.fuzzy)
            tally[how] = tally.get(how, 0) + 1
            old = (it.get("location") or "").split("; L")[0].replace("\t", " ")
            rows.append(f"{it.get('id')}\t{old}\t{new}\t{how}")
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text("\n".join(rows) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError) as e:
        print(f"relocate_findings error: {e}", file=sys.stderr)
        return 1
    print(f"relocated {len(items)} findings -> {a.out}: " + ", ".join(f"{k}={v}" for k, v in sorted(tally.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
