#!/usr/bin/env python3
"""Number-consistency pre-pass for R7 (and R3): find repeated quantities whose values disagree.

Usage:
  numbers_check.py --numbers review/map_numbers.json [--out review/verify/numbers_check.md] [--json]

map_numbers.json (written by the Cartographer): a list of {"quantity": "sample size", "value": "412",
"unit": "participants", "location": "§2.1 L0123"}. Quantities are grouped by normalised name and unit. Two values
agree when they are equal after rounding the more precise one to the other's decimal places (so 41.27% and 41.3%
agree; 41.3% and 42% do not, since 41.3 rounds to 41). Percent signs, thousands separators and a leading "n =" are
ignored. Non-numeric values are listed separately for R7 to judge. The script only lists candidates: R7 decides
whether a difference is an error or a legitimate difference (e.g. another analysis set) and records discrepancies.
Exit 0 (even with mismatches), 1 on bad input.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

NUM_RE = re.compile(r"[-\u2212]?\d[\d,]*(?:\.\d+)?")


def norm_name(q: str) -> str:
    q = re.sub(r"\(.*?\)", " ", (q or "").lower())
    return re.sub(r"[^a-z0-9]+", " ", q).strip()


def parse_value(v: object) -> Decimal | None:
    s = str(v).replace("\u2212", "-")
    s = re.sub(r"^\s*n\s*=\s*", "", s, flags=re.I)
    m = NUM_RE.search(s)
    if not m or len(NUM_RE.findall(s)) != 1:
        return None
    try:
        return Decimal(m.group(0).replace(",", ""))
    except InvalidOperation:
        return None


def agree(a: Decimal, b: Decimal) -> bool:
    da, db = -a.as_tuple().exponent, -b.as_tuple().exponent
    places = max(0, min(da, db))
    q = Decimal(1).scaleb(-places)
    return a.quantize(q, rounding=ROUND_HALF_UP) == b.quantize(q, rounding=ROUND_HALF_UP)


def group(items: list[dict]) -> dict[tuple[str, str], list[dict]]:
    groups: dict[tuple[str, str], list[dict]] = {}
    for it in items:
        if not isinstance(it, dict) or "quantity" not in it or "value" not in it:
            raise ValueError(f"each item needs quantity and value: {it!r}")
        key = (norm_name(it["quantity"]), norm_name(str(it.get("unit", ""))))
        groups.setdefault(key, []).append(it)
    return groups


def find_mismatches(items: list[dict]) -> tuple[list[dict], list[dict]]:
    mismatches, unparsed = [], []
    for (name, unit), its in group(items).items():
        parsed = [(it, parse_value(it["value"])) for it in its]
        unparsed += [it for it, v in parsed if v is None]
        vals = [(it, v) for it, v in parsed if v is not None]
        for i in range(len(vals)):
            for j in range(i + 1, len(vals)):
                (ia, va), (ib, vb) = vals[i], vals[j]
                if not agree(va, vb):
                    mismatches.append({"quantity": name, "unit": unit, "a": ia, "b": ib,
                                       "difference": str(abs(va - vb))})
    return mismatches, unparsed


def render(mismatches: list[dict], unparsed: list[dict]) -> str:
    out = [f"# Number consistency candidates: {len(mismatches)} mismatch(es)", "",
           "| Quantity | Unit | Location A | Value A | Location B | Value B | Difference |", "|---|---|---|---|---|---|---|"]
    out += [f"| {m['quantity']} | {m['unit']} | {m['a'].get('location', '')} | {m['a']['value']} | "
            f"{m['b'].get('location', '')} | {m['b']['value']} | {m['difference']} |" for m in mismatches]
    if unparsed:
        out += ["", "## Values the script could not compare (R7 judges these)", ""]
        out += [f"- {u['quantity']}: {u['value']} ({u.get('location', '')})" for u in unparsed]
    out += ["", "Candidates only: a difference may be a legitimate analysis-set difference that the text must name."]
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--numbers", required=True)
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        items = json.loads(Path(a.numbers).read_text(encoding="utf-8"))
        if not isinstance(items, list):
            raise ValueError("map_numbers.json must be a JSON list")
        mismatches, unparsed = find_mismatches(items)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"numbers_check error: {e}", file=sys.stderr)
        return 1
    text = json.dumps({"mismatches": mismatches, "unparsed": unparsed}, indent=2) if a.json else render(mismatches, unparsed)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(f"{len(mismatches)} mismatch(es), {len(unparsed)} not comparable" + (f" -> {a.out}" if a.out else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
