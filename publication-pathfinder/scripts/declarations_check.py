#!/usr/bin/env python3
"""Check a filled declarations file (assets/declarations_template.json) before submission (Stage 7).

Usage:
  declarations_check.py pub/pack/declarations.json [--required ethics,consent,funding,competing_interests,data_availability]
                        [--out pub/pack/declarations_check.md]

ERRORS (exit 1): no authors; an author without a name or without any CRediT role; a role not among the 14 CRediT roles;
not exactly one corresponding author, or the corresponding author has no email; an ORCID iD with a bad format or check
digit (ISO 7064 11-2); a required statement empty; ai_use.used not true/false; AI used but tools, purposes or the
responsibility statement missing; an AI tool listed as an author.
WARNINGS: a statement that says only "N/A" or "none" with no reason; no author with a writing role; a competing-interests
statement that does not say whether there are any. CRediT records contributions; it does not decide who qualifies as an
author (ICMJE and the venue's policy do). This checks form, not truth: the authors confirm every statement.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

CREDIT_ROLES = ("Conceptualization", "Data curation", "Formal analysis", "Funding acquisition", "Investigation",
                "Methodology", "Project administration", "Resources", "Software", "Supervision", "Validation",
                "Visualization", "Writing - original draft", "Writing - review & editing")
DEFAULT_REQUIRED = ("ethics", "consent", "funding", "competing_interests", "data_availability")
AI_NAMES = re.compile(r"\b(chat ?gpt|gpt-?\d|openai|claude|anthropic|gemini|bard|copilot|llama|mistral|deepseek|"
                      r"large language model|llm)\b", re.I)
BARE_NA = re.compile(r"^\s*(n/?a|none|not applicable|-|nil)\s*\.?\s*$", re.I)
ORCID_RE = re.compile(r"^(?:https?://orcid\.org/)?(\d{4}-\d{4}-\d{4}-\d{3}[\dX])$")


def role_key(role: str) -> str:
    s = unicodedata.normalize("NFKC", role).replace("\u2013", "-").replace("\u2014", "-").lower()
    s = s.replace("conceptualisation", "conceptualization").replace("visualisation", "visualization")
    return re.sub(r"\s+", " ", re.sub(r"\band\b", "&", s)).strip()


ROLE_KEYS = {role_key(r): r for r in CREDIT_ROLES}


def orcid_ok(value: str) -> bool:
    m = ORCID_RE.match(value.strip())
    if not m:
        return False
    digits = m.group(1).replace("-", "")
    total = 0
    for ch in digits[:-1]:
        total = (total + int(ch)) * 2
    check = (12 - total % 11) % 11
    return digits[-1] == ("X" if check == 10 else str(check))


def check_authors(authors: list) -> tuple[list[str], list[str]]:
    errs, warns = [], []
    if not authors:
        return ["no authors listed"], warns
    corresponding = [a for a in authors if a.get("corresponding") is True]
    if len(corresponding) != 1:
        errs.append(f"{len(corresponding)} corresponding authors; exactly one is expected (check the venue's rule)")
    elif not (corresponding[0].get("email") or "").strip():
        errs.append("the corresponding author has no email")
    writing = False
    for i, a in enumerate(authors, 1):
        name = (a.get("name") or "").strip()
        label = name or f"author {i}"
        if not name:
            errs.append(f"author {i} has no name")
        elif AI_NAMES.fullmatch(name.strip()) or re.search(r"\b(chat ?gpt|gpt-?\d|openai|anthropic|copilot|llm)\b", name, re.I):
            errs.append(f"{label}: AI tools cannot be authors; declare them under ai_use")
        elif AI_NAMES.search(name):
            warns.append(f"{label}: name contains an AI tool name; check this is a person, not a tool")
        orcid = (a.get("orcid") or "").strip()
        if orcid and not orcid_ok(orcid):
            errs.append(f"{label}: ORCID {orcid!r} has a bad format or check digit")
        roles = a.get("credit_roles") or []
        if not roles:
            errs.append(f"{label}: no CRediT role")
        for r in roles:
            canon = ROLE_KEYS.get(role_key(r))
            if canon is None:
                errs.append(f"{label}: {r!r} is not a CRediT role")
            elif canon.startswith("Writing"):
                writing = True
    if not writing:
        warns.append("no author has a Writing role (original draft or review & editing)")
    return errs, warns


def check_statements(statements: dict, required: tuple[str, ...]) -> tuple[list[str], list[str]]:
    errs, warns = [], []
    for key in required:
        if not (statements.get(key) or "").strip():
            errs.append(f"statement '{key}' is empty (write 'Not applicable: <reason>' if it does not apply)")
    for key, val in statements.items():
        if key.startswith("_") or not isinstance(val, str):
            continue
        if BARE_NA.match(val):
            warns.append(f"statement '{key}' says only {val.strip()!r}: give the reason it does not apply")
    ci = (statements.get("competing_interests") or "").lower()
    if ci and not re.search(r"\b(no|none|declare|competing|conflict|interest)", ci):
        warns.append("competing_interests does not say clearly whether there are any")
    return errs, warns


def check_ai(ai: dict) -> list[str]:
    used = ai.get("used")
    if not isinstance(used, bool):
        return ["ai_use.used must be true or false"]
    if not used:
        return []
    errs = []
    for key in ("tools", "purposes"):
        if not [x for x in ai.get(key) or [] if str(x).strip()]:
            errs.append(f"AI was used but ai_use.{key} is empty")
    if not (ai.get("responsibility_statement") or "").strip():
        errs.append("AI was used but there is no statement that the authors take responsibility for the content")
    return errs


def check(doc: dict, required: tuple[str, ...] = DEFAULT_REQUIRED) -> tuple[list[str], list[str]]:
    errs, warns = check_authors(doc.get("authors") or [])
    e2, w2 = check_statements(doc.get("statements") or {}, required)
    return errs + e2 + check_ai(doc.get("ai_use") or {}), warns + w2


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file")
    ap.add_argument("--required", default=",".join(DEFAULT_REQUIRED))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        doc = json.loads(Path(a.file).read_text(encoding="utf-8"))
        if not isinstance(doc, dict):
            raise ValueError("declarations file must be a JSON object")
        required = tuple(k.strip() for k in a.required.split(",") if k.strip())
        errs, warns = check(doc, required)
    except (OSError, ValueError, json.JSONDecodeError) as e:
        print(f"declarations_check error: {e}", file=sys.stderr)
        return 1
    except (AttributeError, TypeError) as e:
        print(f"declarations_check error: a field has the wrong type ({e}); compare with assets/declarations_template.json",
              file=sys.stderr)
        return 1
    lines = [f"# Declarations check: {len(errs)} error(s), {len(warns)} warning(s)", ""]
    lines += [f"- ERROR: {e}" for e in errs] + [f"- warning: {w}" for w in warns]
    if not errs and not warns:
        lines.append("No problems found. The authors still confirm every statement is true.")
    text = "\n".join(lines)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
