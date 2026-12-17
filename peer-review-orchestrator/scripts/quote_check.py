#!/usr/bin/env python3
"""Quote gate (rule B1.13 / C2.1): every finding's quote must occur verbatim and exactly once in ms/.

Usage:
  quote_check.py --ms review/ms --ledgers review/ledger/R2.jsonl [more.jsonl ...] [--out review/verify/quote_check.json]
                 [--mark] [--min-words 5] [--max-words 30]

Matching ignores whitespace, curly vs straight quote marks, dashes and markdown emphasis. A quote must have 5-30
words. A finding without a quote passes only if basis is `absent` and `searched` says where it looked.
Prints one line per lens listing failing ids (send them back to that lens once). With --mark, failures get
`"quote_unverified": true` written into the ledger file (second pass) and the exit code is 0.
Exit codes: 0 all pass (or --mark), 1 failures or bad input.
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import intake


def check_item(it, corpus, lo=5, hi=30):
    q = (it.get("quote") or "").strip()
    if not q:
        if it.get("basis") == "absent" and (it.get("searched") or "").strip():
            return None
        return "no quote (only `absent` findings that list what was searched may omit it)"
    n = intake.words(q)
    if not lo <= n <= hi:
        return f"quote has {n} words (need {lo}-{hi})"
    hits = corpus.find(q)
    if not hits:
        return "quote not found verbatim"
    if len(hits) > 1:
        return f"quote not unique ({len(hits)} occurrences, first lines {', '.join('L%04d' % h for h in hits[:3])})"
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ms", required=True)
    ap.add_argument("--ledgers", nargs="+", required=True)
    ap.add_argument("--out")
    ap.add_argument("--mark", action="store_true")
    ap.add_argument("--min-words", type=int, default=5)
    ap.add_argument("--max-words", type=int, default=30)
    a = ap.parse_args(argv)
    try:
        corpus = intake.Corpus(a.ms)
        if not corpus.lines:
            raise ValueError(f"no ms.txt lines in {a.ms}")
        checked, fails = 0, []
        for f in a.ledgers:
            rows = [json.loads(l) for l in Path(f).read_text(encoding="utf-8").splitlines() if l.strip()]
            bad = set()
            for it in rows:
                checked += 1
                why = check_item(it, corpus, a.min_words, a.max_words)
                if why:
                    bad.add(it.get("id"))
                    fails.append({"id": it.get("id"), "lens": it.get("lens") or Path(f).stem, "file": str(f), "reason": why})
            if a.mark and bad:
                for it in rows:
                    if it.get("id") in bad:
                        it["quote_unverified"] = True
                Path(f).write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError) as e:
        print(f"quote_check error: {e}", file=sys.stderr)
        return 1
    res = {"checked": checked, "passed": checked - len(fails), "failed": fails}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=2), encoding="utf-8")
    by = {}
    for x in fails:
        by.setdefault(x["lens"], []).append(f"{x['id']} ({x['reason']})")
    print(f"quote check: {res['passed']}/{checked} pass")
    for lens, v in by.items():
        print(f"  {lens}: " + "; ".join(v))
    if fails and a.mark:
        print(f"marked {len(fails)} finding(s) quote_unverified; they go to Stage 4")
        return 0
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
