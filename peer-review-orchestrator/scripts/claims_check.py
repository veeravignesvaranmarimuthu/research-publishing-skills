#!/usr/bin/env python3
"""Validate R4's claim-evidence matrix (Stage 3, after the quote gate).

Usage:
  claims_check.py --map review/map.md --claims review/ledger/R4_claims.csv --ledger-dir review/ledger
                  [--out review/verify/claims_check.md]

R4_claims.csv columns: claim_id, claim_type, location, evidence_refs, strength, finding_id
  claim_type: causal | mechanistic | generalisation | superiority | safety | novelty | other
  strength:   Strong | Adequate | Weak | Unsupported
ERRORS (exit 1): a claim id C<n> in map.md with no row; a row whose claim id is not in map.md; a bad claim_type or
strength; a Weak or Unsupported row without a finding_id, or whose finding_id is not in any ledger/*.jsonl; a Strong or
Adequate row with empty evidence_refs. Output lists ids and counts only, never claim text. Exit 1 on errors or bad
input, else 0. Failures go back to R4 once (same rule as the quote gate).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

CLAIM_RE = re.compile(r"\bC(\d{1,3})\b")
TYPES = {"causal", "mechanistic", "generalisation", "superiority", "safety", "novelty", "other"}
STRENGTHS = {"Strong", "Adequate", "Weak", "Unsupported"}
COLUMNS = ["claim_id", "claim_type", "location", "evidence_refs", "strength", "finding_id"]
PRIORITY = ("causal", "generalisation", "safety", "mechanistic", "superiority", "novelty", "other")


def map_claim_ids(map_text: str) -> set[str]:
    """Claim ids from the Cartographer's Claims section (falls back to the whole map)."""
    m = re.search(r"(?ims)^#+\s*(?:\d+\.\s*)?claims\b.*?(?=^#+\s|\Z)", map_text)
    scope = m.group(0) if m else map_text
    return {f"C{int(n)}" for n in CLAIM_RE.findall(scope)}


def ledger_ids(ledger_dir: Path) -> set[str]:
    ids: set[str] = set()
    for p in sorted(ledger_dir.glob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                obj = json.loads(line)
                if not isinstance(obj, dict):
                    raise ValueError(f"{p.name}: a line is not a JSON object")
                ids.add(str(obj.get("id", "")))
    return ids


def normalise_id(cid: str) -> str:
    m = re.fullmatch(r"\s*C0*(\d{1,3})\s*", cid or "")
    return f"C{int(m.group(1))}" if m else (cid or "").strip()


def check(claims: set[str], rows: list[dict], findings: set[str]) -> tuple[list[str], dict]:
    errs: list[str] = []
    seen: set[str] = set()
    by_type: dict[str, int] = {}
    for i, r in enumerate(rows, 2):
        cid = normalise_id(r.get("claim_id", ""))
        seen.add(cid)
        ctype = (r.get("claim_type") or "").strip().lower()
        strength = (r.get("strength") or "").strip().capitalize()
        fid = (r.get("finding_id") or "").strip()
        if cid not in claims:
            errs.append(f"row {i}: {cid or '(blank)'} is not a claim id in map.md")
        if ctype not in TYPES:
            errs.append(f"row {i} ({cid}): claim_type {ctype!r} not in {sorted(TYPES)}")
        else:
            by_type[ctype] = by_type.get(ctype, 0) + 1
        if strength not in STRENGTHS:
            errs.append(f"row {i} ({cid}): strength {r.get('strength')!r} not in {sorted(STRENGTHS)}")
        if strength in ("Weak", "Unsupported"):
            if not fid:
                errs.append(f"row {i} ({cid}): {strength} claim has no finding_id")
            elif fid not in findings:
                errs.append(f"row {i} ({cid}): finding_id {fid} not found in ledger/*.jsonl")
        if strength in ("Strong", "Adequate") and not (r.get("evidence_refs") or "").strip():
            errs.append(f"row {i} ({cid}): {strength} needs evidence_refs (table, figure, result or citation ids)")
    for cid in sorted(claims - seen, key=lambda c: int(c[1:])):
        errs.append(f"{cid} from map.md has no row in R4_claims.csv")
    summary = {"claims_in_map": len(claims), "rows": len(rows), "by_type": {t: by_type[t] for t in PRIORITY if t in by_type}}
    return errs, summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--map", required=True)
    ap.add_argument("--claims", required=True)
    ap.add_argument("--ledger-dir", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        claims = map_claim_ids(Path(a.map).read_text(encoding="utf-8"))
        with open(a.claims, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            missing_cols = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
            if missing_cols:
                raise ValueError(f"R4_claims.csv is missing columns {missing_cols}")
            rows = list(reader)
        errs, summary = check(claims, rows, ledger_ids(Path(a.ledger_dir)))
    except (OSError, ValueError, json.JSONDecodeError, csv.Error) as e:
        print(f"claims_check error: {e}", file=sys.stderr)
        return 1
    lines = [f"# Claim-evidence check: {len(errs)} error(s)", "", f"Summary: {json.dumps(summary)}", ""]
    lines += [f"- {e}" for e in errs] or ["All claims in map.md have a valid row."]
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
