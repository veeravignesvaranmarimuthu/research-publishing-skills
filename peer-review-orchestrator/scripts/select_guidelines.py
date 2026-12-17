#!/usr/bin/env python3
"""Pick candidate reporting guidelines from the dated catalogue (references/reporting_guidelines.json).

Usage:
  select_guidelines.py --design randomized_trial [--design ...] [--feature ai|llm|psychology ...]
                       [--catalog FILE] [--max-age-days 365] [--today YYYY-MM-DD] [--json]
  select_guidelines.py --list-designs

A selection aid, not a compliance check: every candidate must be confirmed by the agent and its official checklist
opened in this run (URL given). Entries never verified, or verified more than --max-age-days ago, are marked `verify`.
Base guidelines are always returned for a design; extensions tagged with a feature (e.g. `ai`) only when that feature
is passed. Exit 0 with results, 2 when no guideline matches (say "check whether a reporting guideline applies"),
1 on bad input.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_CATALOG_DIRS = (HERE.parent / "references", HERE.parent.parent / "shared" / "references")


def find_catalog(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit)
    for d in DEFAULT_CATALOG_DIRS:
        p = d / "reporting_guidelines.json"
        if p.exists():
            return p
    raise FileNotFoundError("reporting_guidelines.json not found in references/")


def load_catalog(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data.get("guidelines"), list) or not isinstance(data.get("study_types"), dict):
        raise ValueError("catalogue needs 'guidelines' (list) and 'study_types' (object)")
    return data


def freshness(verified_on: str | None, today: dt.date, max_age_days: int) -> str:
    if not verified_on:
        return "verify (never checked)"
    age = (today - dt.date.fromisoformat(verified_on)).days
    return "current" if age <= max_age_days else f"verify ({age} days since check)"


def select(catalog: dict, designs: list[str], features: list[str], today: dt.date,
           max_age_days: int = 365) -> list[dict]:
    unknown = [d for d in designs if d not in catalog["study_types"]]
    if unknown:
        raise ValueError(f"unknown design(s) {unknown}; see --list-designs")
    wanted, feats, out = set(designs), set(features), []
    for g in catalog["guidelines"]:
        if not wanted & set(g.get("study_types", [])):
            continue
        need = set(g.get("features", []))
        if need and not need & feats:
            continue
        out.append({"id": g["id"], "name": g["name"], "version": g["version"], "url": g["url"],
                    "verified_on": g.get("verified_on"), "status": freshness(g.get("verified_on"), today, max_age_days),
                    "kind": "extension" if need else "base", "notes": g.get("notes", "")})
    return out


def render(rows: list[dict]) -> str:
    lines = ["| Guideline | Version | Kind | Status | Official source | Notes |", "|---|---|---|---|---|---|"]
    lines += [f"| {r['name']} ({r['id']}) | {r['version']} | {r['kind']} | {r['status']} | {r['url']} | {r['notes']} |"
              for r in rows]
    lines.append("")
    lines.append("Open each official checklist in this run before using it; completeness is not quality.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--design", action="append", default=[])
    ap.add_argument("--feature", action="append", default=[])
    ap.add_argument("--catalog")
    ap.add_argument("--max-age-days", type=int, default=365)
    ap.add_argument("--today")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--list-designs", action="store_true")
    a = ap.parse_args(argv)
    try:
        cat = load_catalog(find_catalog(a.catalog))
        if a.list_designs:
            for k, v in cat["study_types"].items():
                print(f"{k}: {v}")
            return 0
        if not a.design:
            raise ValueError("give at least one --design (or --list-designs)")
        today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
        rows = select(cat, a.design, a.feature, today, a.max_age_days)
    except (OSError, ValueError, KeyError) as e:
        print(f"select_guidelines error: {e}", file=sys.stderr)
        return 1
    if not rows:
        print("No catalogued guideline matches: check whether a reporting guideline applies (EQUATOR Network).")
        return 2
    print(json.dumps(rows, indent=2) if a.json else render(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
