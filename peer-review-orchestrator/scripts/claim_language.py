#!/usr/bin/env python3
"""Strong-claim and causal-language pre-pass for R4 (Stage 3): list candidate wording with line anchors.

Usage:
  claim_language.py --ms review/ms [--out review/verify/claim_language.md] [--json]

Scans ms/sections/*.txt (lines `L0001| ...`) for causal verbs ("causes", "leads to", "effect of", "due to",
"results in"), proof words ("proves", "confirms", "demonstrates", "guarantees", "establishes") and superlatives or
unqualified claims ("first", "novel", "optimal", "superior", "robust", "validated", "significant(ly)" without a test
nearby). Each hit gets its line, section, category and the term; R4 decides whether the design supports the wording
(an RCT may say "effect of"; an observational study usually should not). Lexical only: it misses paraphrase and
flags legitimate uses. References sections are skipped. Exit 0, 1 on bad input.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PATTERNS = {
    "causal": r"\b(caus(?:e|es|ed|ing)|lead(?:s)? to|led to|result(?:s|ed)? in|effect of|impact of|due to|"
              r"attributable to|driv(?:e|es|en) by|determin(?:e|es|ed) by)\b",
    "proof": r"\b(prov(?:e|es|ed|en)|confirm(?:s|ed)?|demonstrat(?:e|es|ed)|guarantee(?:s|d)?|establish(?:es|ed)?)\b",
    "superlative": r"\b(first|novel|unprecedented|optimal|superior|best|robust|validated|definitive(?:ly)?)\b",
    "significance": r"\bsignifican(?:t|tly|ce)\b",
}
TEST_NEAR = re.compile(r"\bp\s*[<=>\u2264]|\b(?:CI|confidence interval|chi|test(?:ed|s)?)\b|\b[tFz]\s*\(|\u03c72", re.I)
LINE_RE = re.compile(r"^L(\d{4,})\|\s?(.*)$")
SKIP_SECTION = re.compile(r"reference|bibliograph|works cited|acknowledg", re.I)


def scan_lines(lines: list[str], section: str) -> list[dict]:
    hits = []
    for raw in lines:
        m = LINE_RE.match(raw)
        if not m:
            continue
        num, text = m.group(1), m.group(2)
        for cat, pat in PATTERNS.items():
            for t in re.finditer(pat, text, re.I):
                if cat == "significance" and TEST_NEAR.search(text):
                    continue
                hits.append({"line": f"L{num}", "section": section, "category": cat, "term": t.group(0).lower()})
    return hits


def scan(ms_dir: Path) -> list[dict]:
    sec_dir = ms_dir / "sections"
    files = sorted(sec_dir.glob("*.txt")) if sec_dir.exists() else []
    if not files:
        raise FileNotFoundError(f"no sections/*.txt under {ms_dir} (run intake.py first)")
    hits = []
    for f in files:
        if SKIP_SECTION.search(f.stem):
            continue
        hits += scan_lines(f.read_text(encoding="utf-8").splitlines(), f.stem)
    return hits


def render(hits: list[dict]) -> str:
    counts: dict[str, int] = {}
    for h in hits:
        counts[h["category"]] = counts.get(h["category"], 0) + 1
    out = [f"# Claim-language candidates: {len(hits)} hit(s) {json.dumps(counts)}", "",
           "| Line | Section | Category | Term |", "|---|---|---|---|"]
    out += [f"| {h['line']} | {h['section']} | {h['category']} | {h['term']} |" for h in hits]
    out += ["", "Candidates only. R4 judges each against the design (causal wording needs a causal design or an "
                "identification strategy) and raises findings with a defensible alternative wording."]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ms", required=True)
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        hits = scan(Path(a.ms))
    except (OSError, UnicodeDecodeError) as e:
        print(f"claim_language error: {e}", file=sys.stderr)
        return 1
    text = json.dumps(hits, indent=2) if a.json else render(hits)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(f"{len(hits)} candidate(s)" + (f" -> {a.out}" if a.out else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
