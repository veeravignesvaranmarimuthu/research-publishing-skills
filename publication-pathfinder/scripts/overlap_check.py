#!/usr/bin/env python3
"""Text overlap between a manuscript and earlier texts (thesis, sibling papers), standard library only.

Finds shared word sequences (default 8 words) and merges them into passages, reported by length.
This is a self-check before submission, not a similarity score: journals run their own checks.

Usage: python overlap_check.py THIS_PAPER OTHER1 [OTHER2 ...] --out pub/readiness/overlap.md [--n 8] [--min-words 25]
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _text import read_text  # noqa: E402

CUT = re.compile(r"^\s*#*\s*(references|bibliography|works cited)\s*$", re.I | re.M)


def words(path):
    t = read_text(path)
    m = list(CUT.finditer(t))
    if m:
        t = t[:m[-1].start()]
    return re.findall(r"[a-z0-9]+(?:[-'][a-z0-9]+)*", t.lower())


def passages(a, b, n):
    grams = {}
    for i in range(len(b) - n + 1):
        grams.setdefault(tuple(b[i:i + n]), i)
    hits = [i for i in range(len(a) - n + 1) if tuple(a[i:i + n]) in grams]
    out, start, prev = [], None, None
    for i in hits:
        if start is None:
            start = prev = i
        elif i <= prev + 1:
            prev = i
        else:
            out.append((start, prev + n))
            start = prev = i
    if start is not None:
        out.append((start, prev + n))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paper")
    ap.add_argument("others", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=8)
    ap.add_argument("--min-words", type=int, default=25)
    a = ap.parse_args()
    pw = words(a.paper)
    lines = [f"# Overlap check: {Path(a.paper).name}", "",
             f"Shared runs of {a.n}+ words, merged into passages; passages under {a.min_words} words are counted but not listed. References are excluded.",
             "Rewrite shared passages in the introduction, discussion and conclusion; cite the earlier work where methods wording is reused; disclose thesis derivation.", ""]
    lines += ["| Compared with | Words in paper | Words shared | Share | Passages listed |", "|---|---|---|---|---|"]
    details = []
    for o in a.others:
        ow = words(o)
        ps = passages(pw, ow, a.n)
        covered = set()
        for s, e in ps:
            covered.update(range(s, e))
        big = [(s, e) for s, e in ps if e - s >= a.min_words]
        lines.append(f"| {Path(o).parent.name}/{Path(o).name} | {len(pw)} | {len(covered)} | {100 * len(covered) / max(len(pw), 1):.1f}% | {len(big)} |")
        if big:
            details += ["", f"## Shared with {Path(o).parent.name}/{Path(o).name}", ""]
            for s, e in sorted(big, key=lambda x: x[0] - x[1])[:30]:
                details.append(f"- **{e - s} words**: \"{' '.join(pw[s:e])[:400]}\"")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(lines + details) + "\n", encoding="utf8")
    print("\n".join(lines[5:]))


if __name__ == "__main__":
    main()
