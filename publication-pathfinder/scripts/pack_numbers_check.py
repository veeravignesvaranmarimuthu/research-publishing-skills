#!/usr/bin/env python3
"""Check that every number in a framing or pack text (abstract, highlights, cover letter, plain-language summary,
graphical-abstract text, response letter) is a number the manuscript reports.

Usage:
  pack_numbers_check.py --ms pub/ms/ms.txt --text pub/pack/framing.md [--text pub/pack/cover_letter.md ...]
                        [--out pub/pack/numbers_check.md] [--ignore-years]

A number counts as found when the manuscript contains the same value, allowing for rounding to the precision used in
the text (41.27 in the manuscript supports 41.3 or 41 in the text) and for thousands separators and the Unicode minus.
Source anchors written by the framing editor as `[src: L0123]` (or `[src: L0123-L0130]`) are checked strictly: each
number in that sentence must appear on those lines. Small counting words are ignored: integers 0-10 with no unit or
percent sign attached ("3 aims" is skipped, "3 h" is not if written "3h"), list numbering and, with --ignore-years, 4-digit years 1900-2100. Exit 1 if any number is unsupported
(the author checks each: a correct number may come from a source the manuscript cites), 0 otherwise.
"""
from __future__ import annotations

import argparse
import re
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

NUM_RE = re.compile(r"(?<![\w.])[-\u2212]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?![\d,]\d|\.\d|\d)")
ANCHOR_RE = re.compile(r"\[src:\s*L(\d+)(?:\s*-\s*L?(\d+))?\]", re.I)
LINE_RE = re.compile(r"^L(\d{4,})\|\s?(.*)$")
SENTENCE_RE = re.compile(r"(?:[^.!?\n]|(?<=\d)\.(?=\d))+(?:[.!?]|$)")


def to_decimal(tok: str) -> Decimal | None:
    try:
        return Decimal(tok.replace("\u2212", "-").replace(",", ""))
    except InvalidOperation:
        return None


def numbers_in(text: str) -> list[tuple[str, Decimal, int]]:
    """(token, value, end position) for each number; a unit glued to the number ("12mg") does not hide it."""
    out = []
    for m in NUM_RE.finditer(text):
        d = to_decimal(m.group(0))
        if d is not None:
            out.append((m.group(0), d, m.end()))
    return out


def supported(value: Decimal, pool: list[Decimal]) -> bool:
    places = max(0, -value.as_tuple().exponent)
    q = Decimal(1).scaleb(-places)
    for p in pool:
        if p == value:
            return True
        if max(0, -p.as_tuple().exponent) >= places and p.quantize(q, rounding=ROUND_HALF_UP) == value:
            return True
    return False


def trivial(tok: str, value: Decimal, after: str, ignore_years: bool) -> bool:
    """Small counting integers (0-10) with no unit glued on and no percent sign are not checked."""
    has_unit = bool(re.match(r"\s*%|[A-Za-z\u00b5\u00b0]", after))
    if "." not in tok and 0 <= value <= 10 and not has_unit:
        return True
    if ignore_years and re.fullmatch(r"(19|20)\d\d|2100", tok):
        return True
    return False


def load_ms(path: Path) -> dict[int, str]:
    lines: dict[int, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        m = LINE_RE.match(raw)
        if m:
            lines[int(m.group(1))] = m.group(2)
    if not lines:
        raise ValueError(f"{path} has no numbered lines (L0001| ...): run intake.py first")
    return lines


def check_text(text: str, ms: dict[int, str], ignore_years: bool = False) -> list[dict]:
    pool = [d for line in ms.values() for _, d, _ in numbers_in(line)]
    problems = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for sent in SENTENCE_RE.findall(line):
            anchors = ANCHOR_RE.findall(sent)
            local = None
            if anchors:
                local = []
                for a, b in anchors:
                    lo, hi = int(a), int(b or a)
                    local += [d for n in range(lo, hi + 1) for _, d, _ in numbers_in(ms.get(n, ""))]
            body = ANCHOR_RE.sub("", sent)
            for tok, val, end in numbers_in(body):
                if trivial(tok, val, body[end:end + 3], ignore_years):
                    continue
                if local is not None and not supported(abs(val), [abs(x) for x in local]):
                    problems.append({"line": lineno, "number": tok, "why": "not on the anchored manuscript lines"})
                elif local is None and not supported(abs(val), [abs(x) for x in pool]):
                    problems.append({"line": lineno, "number": tok, "why": "not found in the manuscript"})
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ms", required=True)
    ap.add_argument("--text", action="append", required=True)
    ap.add_argument("--out")
    ap.add_argument("--ignore-years", action="store_true")
    a = ap.parse_args(argv)
    try:
        ms = load_ms(Path(a.ms))
        report = ["# Pack number check", ""]
        total = 0
        for t in a.text:
            probs = check_text(Path(t).read_text(encoding="utf-8"), ms, a.ignore_years)
            total += len(probs)
            report.append(f"## {Path(t).name}: {len(probs)} unsupported number(s)")
            report += [f"- line {p['line']}: {p['number']} ({p['why']})" for p in probs] or ["- all numbers found"]
            report.append("")
    except (OSError, ValueError) as e:
        print(f"pack_numbers_check error: {e}", file=sys.stderr)
        return 1
    report.append("Each flagged number must be corrected, or traced by the author to a cited source.")
    text = "\n".join(report)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
