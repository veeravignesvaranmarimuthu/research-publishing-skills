#!/usr/bin/env python3
"""Lint the rendered review report (Stage 6).

Usage:
  lint_report.py --report review/out/review_report.md --findings review/adjudicated.jsonl [--ms review/ms]
                 [--no-header-check] [--recheck]

ERRORS (exit 1): table row cell count differs from its header; a table row broken across lines or containing <br>;
a list item or paragraph cut mid-sentence or ending in an ellipsis (never truncate); a finding id in the ledger missing
from the report, or an id in the report missing from the ledger; missing header lines (readiness, both totals,
`Scores are uncalibrated`) unless --no-header-check; with --ms, a ledger quote that is not verbatim and unique.
v3.1 ERRORS: a Major-comment entry (MAJ- id in the "Major comments" section) without Why, Action and Location;
phrases that announce an editorial outcome as fact ("will/must/should be rejected or accepted", "recommend rejection",
"recommend acceptance") anywhere, since the report only *suggests* an outcome; a suggested outcome outside the header
(warning only: text after the first `## ` heading); a missing "Draft for the authors" accountability line in the header.
WARNINGS (printed, exit 0): long double-quoted passages in the report that are not in the manuscript; dismissive or
absolute wording ("obviously", "clearly wrong", "the authors fail to", "sloppy", "careless", "poorly written",
"nonsense", "trivial", "fatally") that reads as criticism of people rather than the work.
--no-actionability-check skips the Major-comment field check (e.g. for recheck reports).
Failures go back to the Renderer. Exit 1 on errors or bad input.
"""
import argparse, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import intake

ID_RE = re.compile(r"\b(?:MAJ|MOD|MIN)-\d+\b")
DECISION_RE = re.compile(r"\b(will|must|should) be (rejected|accepted)\b|\brecommend (rejection|acceptance)\b", re.I)
OUTCOME_RE = re.compile(r"\b(outcome today|decision suggested|suggested decision|predicted outcome)\b", re.I)
TONE_RE = re.compile(r"\b(obviously|clearly wrong|the authors fail(?:ed)? to|sloppy|careless|poorly written|nonsense|"
                     r"(?<!-)trivial|fatally|incompetent|lazy)\b", re.I)
MAJOR_FIELDS = {"why": r"\bwhy\b", "action": r"\baction\b", "location": r"\blocation\b"}
DANGLING = {"and", "or", "the", "of", "to", "a", "an", "with", "in", "for", "that", "which", "is", "are", "by", "on"}


def cells(line):
    s = line.strip()
    s = s[1:] if s.startswith("|") else s
    s = s[:-1] if s.endswith("|") and not s.endswith("\\|") else s
    return len(re.split(r"(?<!\\)\|", s))


def lint(text, ids, header=True):
    errs, lines = [], text.splitlines()
    i = 0
    while i < len(lines):
        if lines[i].lstrip().startswith("|"):
            j = i
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                j += 1
            block = lines[i:j]
            n = cells(block[0])
            for k, row in enumerate(block, i + 1):
                if cells(row) != n:
                    errs.append(f"line {k}: table row has {cells(row)} cells, header has {n}")
                if not row.rstrip().endswith("|"):
                    errs.append(f"line {k}: table row does not end with '|' (broken row)")
                if re.search(r"<br\s*/?>", row, re.I):
                    errs.append(f"line {k}: line break inside a table cell")
            if j < len(lines) and lines[j].strip() and block[-1].rstrip() and not block[-1].rstrip().endswith("|"):
                errs.append(f"line {j + 1}: table row continues on the next line")
            i = j
        else:
            i += 1
    for k, l in enumerate(lines, 1):
        s = l.rstrip()
        if re.search(r"(\.\.\.|…)$", s) and not s.lstrip().startswith("|"):
            errs.append(f"line {k}: ends with an ellipsis (truncated?)")
        nxt = lines[k].strip() if k < len(lines) else ""
        if re.match(r"^\s*([-*]|\d+[.)])\s+\S", s) and (not nxt or nxt.startswith("#")):
            last = re.findall(r"[A-Za-z]+|[^\sA-Za-z]", s)[-1].lower()
            if last in DANGLING or last in (",", ";", ":", "(", "-"):
                errs.append(f"line {k}: list item cut mid-sentence ({last!r})")
            elif len(s.split()) >= 12 and not re.search(r"[.!?)\]\"'`|\u201d]$", s):
                errs.append(f"line {k}: last list item is long and has no closing punctuation: cut mid-sentence?")
    found = set(ID_RE.findall(text))
    for m in sorted(ids - found):
        errs.append(f"finding {m} is in the ledger but not in the report")
    for m in sorted(found - ids):
        errs.append(f"report cites {m}, which is not in the ledger")
    if header:
        low = text.lower()
        if not re.search(r"\b(not ready|ready after p1|ready)\b", low):
            errs.append("header: readiness missing")
        if "as it stands" not in low or "excluding pending" not in low:
            errs.append("header: both totals (as it stands / excluding pending) required")
        if "scores are uncalibrated" not in low:
            errs.append("header: missing the 'Scores are uncalibrated' line")
    return errs


def split_header(text):
    m = re.search(r"(?m)^## ", text)
    return (text[:m.start()], text[m.start():]) if m else (text, "")


def major_section(text):
    m = re.search(r"(?ims)^##\s*\d*\.?\s*major comments.*?(?=^##\s|\Z)", text)
    return m.group(0) if m else ""


def lint_tone(text, actionability=True):
    """Tone, decision-phrase and actionability checks. Returns (errors, warnings)."""
    errs, warns = [], []
    header, body = split_header(text)
    for k, l in enumerate(text.splitlines(), 1):
        if DECISION_RE.search(l):
            errs.append(f"line {k}: states an editorial outcome as fact; the report only suggests one")
        for m in TONE_RE.finditer(l):
            warns.append(f"line {k}: wording {m.group(0)!r} criticises people or is absolute; critique the work")
    body_lines = body.splitlines()
    offset = len(header.splitlines())
    for k, l in enumerate(body_lines, offset + 1):
        if OUTCOME_RE.search(l) and "|" not in l:
            warns.append(f"line {k}: suggested outcome repeated outside the header (keep it in the header)")
    if "draft for the authors" not in header.lower():
        errs.append("header: missing the 'Draft for the authors' accountability line")
    if actionability:
        sec = major_section(text)
        chunks = re.split(r"(?m)(?=^[\s#*>|-]*(?:\d+[.)]\s*)?\**MAJ-\d+\b)", sec)
        for ch in chunks:
            mid = re.match(r"[\s#*>|-]*(?:\d+[.)]\s*)?\**(MAJ-\d+)", ch)
            if not mid:
                continue
            missing = [f for f, pat in MAJOR_FIELDS.items() if not re.search(pat, ch, re.I)]
            if missing:
                errs.append(f"{mid.group(1)}: Major comment lacks {', '.join(missing)}")
    return errs, warns


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", required=True)
    ap.add_argument("--findings", required=True)
    ap.add_argument("--ms")
    ap.add_argument("--no-header-check", action="store_true")
    ap.add_argument("--recheck", action="store_true", help="recheck report: old ids may appear without being in the ledger")
    ap.add_argument("--no-actionability-check", action="store_true")
    a = ap.parse_args(argv)
    try:
        text = Path(a.report).read_text(encoding="utf-8")
        fnd = [json.loads(l) for l in Path(a.findings).read_text(encoding="utf-8").splitlines() if l.strip()]
        ids = {f["id"] for f in fnd if ID_RE.fullmatch(str(f.get("id", "")))}
        errs = lint(text, ids, not a.no_header_check)
        if a.recheck:
            errs = [e for e in errs if "not in the ledger" not in e]
        t_errs, warns = lint_tone(text, not (a.no_actionability_check or a.recheck))
        if a.no_header_check:
            t_errs = [e for e in t_errs if not e.startswith("header:")]
        errs += t_errs
        if a.ms:
            c = intake.Corpus(a.ms)
            for f in fnd:
                if f.get("quote") and len(c.find(f["quote"])) != 1:
                    errs.append(f"{f['id']}: quote is not verbatim and unique in ms/")
            for q in re.findall(r"[\"“]([^\"”]{50,300})[\"”]", text):
                if not c.find(q) and not any(q.strip() in str(v) for f in fnd for v in f.values()):
                    warns.append(f"quoted passage not found in ms/: {q[:60]}...")
    except (OSError, ValueError, KeyError) as e:
        print(f"lint_report error: {e}", file=sys.stderr)
        return 1
    for w in warns:
        print("WARN:", w)
    for e in errs:
        print("ERROR:", e)
    print(f"lint: {len(errs)} error(s), {len(warns)} warning(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
