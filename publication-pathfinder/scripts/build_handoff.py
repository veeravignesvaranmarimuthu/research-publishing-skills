#!/usr/bin/env python3
"""Build review/handoff_in.json (contract v1.1) from pub/inputs.md, pub/profile.md and pub/pack/rules.md.

Deterministic, no network (standard library only). Then validate with:
  python scripts/handoff.py validate-in review/handoff_in.json

Usage:
  python build_handoff.py --stage 3B|4|4R|8 --mode triage|standard|full|recheck --manuscript FILE
         [--pub pub] [--out review/handoff_in.json] [--budget normal|economy] [--review-dir review]
         [--field-pack health-medicine|natural-sciences|engineering-computing|social-sciences-education|humanities-arts]
         [--target-venue NAME] [--previous-review-dir DIR]
Inputs.md uses the Part A form (KEY: value). Optional extra lines it may hold (all optional):
  PENDING_BY_DESIGN: text | due date;  text | due date
  PLACEHOLDER_MARKERS: [AUTHOR TO COMPLETE]; [AUTHOR TO CONFIRM]
  FOCUS: methods; statistics
CONSTRAINTS are split on ';' and written as AUTHOR_CONSTRAINTS (text, fixed_by from "(fixed by X)").
Reuse: when review/ms/manuscript.sha256 equals the manuscript hash, `reuse` is filled so the orchestrator skips intake and triage.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

VERSION = "3.1"
CONTRACT_VERSION = "1.1"
PERMISSIONS = {"own work": "own work", "own": "own work", "co-authors agreed": "co-authors agreed",
               "coauthors agreed": "co-authors agreed", "co-authors": "co-authors agreed"}
RETENTIONS = {"keep": "keep", "delete": "delete ms copies after delivery",
              "delete ms copies after delivery": "delete ms copies after delivery"}


def yes_no(v):
    s = (v or "").strip().lower()
    out = True if s.startswith(("yes", "y ", "true")) or s == "y" else False if s.startswith(("no", "false")) or s == "n" else None
    if s and out is None:
        print(f"build_handoff warning: AI_POLICY_CHECKED {v!r} not understood; sent as unknown", file=sys.stderr)
    return out


def known(inp, key, table):
    """Normalise an inputs.md value; warn (never guess) when a non-empty value is not recognised."""
    raw = (inp.get(key) or "").strip()
    s = raw.lower()
    hit = table.get(s) or next((v for k, v in table.items() if s.startswith(k)), None) if s else None
    if raw and hit is None:
        print(f"build_handoff warning: {key} {raw!r} not understood; sent as unknown so the orchestrator asks",
              file=sys.stderr)
    return hit
PACKS = [
    ("health-medicine", r"biomech|sport|kinesiol|health|medic|clinic|nurs|patient|public health|pharm|dental|epidemi"),
    ("engineering-computing", r"engineer|comput|software|machine learning|\bai\b|robot|construction|built environment|electr"),
    ("natural-sciences", r"biolog|chemi|physic|botan|ecolog|geolog|earth|astronom|zoolog|agricultur|environment"),
    ("social-sciences-education", r"educat|psycholog|sociolog|econom|business|management|politic|social|marketing"),
    ("humanities-arts", r"histor|philosoph|literat|law\b|legal|art\b|arts\b|music|linguist|theolog|humanit"),
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_kv(path):
    """Parse KEY: value lines (value may continue on indented lines). Key = text before the first ':' up to ' (' or ' /'."""
    kv, last = {}, None
    p = Path(path)
    if not p.exists():
        return kv
    for ln in p.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s*[-*]?\s*\**([A-Z][A-Z_ /()]*?)(?:\s*\([^)]*\))?\**\s*:\**\s*(.*)$", ln)
        if m and m.group(1).strip().replace(" ", "_").replace("/", "_").isupper():
            last = re.sub(r"[ /]+", "_", m.group(1).strip()).strip("_")
            kv[last] = m.group(2).strip()
        elif last and ln.startswith((" ", "\t")) and ln.strip():
            kv[last] += " " + ln.strip()
    return kv


def clean(v):
    v = (v or "").strip()
    return None if v.lower() in ("", "none", "n/a", "unknown", "-", "<none>") else v


def split_list(v):
    return [x.strip() for x in re.split(r";|\n", v or "") if x.strip() and x.strip().lower() != "none"]


def infer_pack(field_text):
    t = (field_text or "").lower()
    for name, pat in PACKS:
        if re.search(pat, t):
            return name
    return None


def build(a):
    pub = Path(a.pub)
    inp = read_kv(pub / "inputs.md")
    prof = read_kv(pub / "profile.md")
    rules = pub / "pack" / "rules.md"
    ms_hash = sha256(a.manuscript)
    field = clean(inp.get("FIELD_SUBFIELD") or inp.get("FIELD")) or clean(prof.get("FIELD")) or "unknown"
    constraints = []
    for c in split_list(inp.get("CONSTRAINTS", "")):
        m = re.search(r"\(\s*fixed by\s+([^)]+)\)", c, re.I)
        constraints.append({"text": re.sub(r"\s*\(\s*fixed by[^)]*\)", "", c).strip(), "fixed_by": m.group(1).strip() if m else None})
    pending = []
    for item in split_list(inp.get("PENDING_BY_DESIGN", "")):
        t, _, due = item.partition("|")
        pending.append({"text": t.strip(), "due": clean(due)})
    markers = split_list(inp.get("PLACEHOLDER_MARKERS", "")) or ["[AUTHOR TO COMPLETE]", "[AUTHOR TO CONFIRM]", "[AUTHOR TO ADD]"]
    venue = a.target_venue or clean(inp.get("TARGET_JOURNAL")) or "unknown"
    review = Path(a.review_dir)
    reuse = {"review_dir": None, "intake_dir": None, "manuscript_sha256": None, "target_venue_at_triage": None}
    sha_file = review / "ms" / "manuscript.sha256"
    if sha_file.exists() and sha_file.read_text().split()[0:1] == [ms_hash]:
        reuse = {"review_dir": str(review), "intake_dir": str(review / "ms"), "manuscript_sha256": ms_hash,
                 "target_venue_at_triage": clean(a.triage_venue) or (venue if venue != "unknown" else "unknown")}
    part_a = {
        "TARGET_VENUE": venue,
        "VENUE_RULES": (str(rules) + (" ; " + str(pub / "readiness" / "benchmark.md") if (pub / "readiness" / "benchmark.md").exists() else "")) if rules.exists() else None,
        "FIELD": field,
        "MANUSCRIPT_TYPE": clean(prof.get("ARTICLE_TYPE") or prof.get("MANUSCRIPT_TYPE")),
        "DOCUMENT_TYPE": clean(inp.get("DOCUMENT_TYPE")) or "journal article",
        "RESEARCH_PROBLEM": clean(prof.get("RQ_OR_AIM") or prof.get("RESEARCH_QUESTION")),
        "OBJECTIVES": clean(prof.get("OBJECTIVES")),
        "AUTHOR_CONSTRAINTS": constraints,
        "PENDING_BY_DESIGN": pending,
        "PLACEHOLDER_MARKERS": markers,
        "DEADLINE_CONTEXT": clean(inp.get("DEADLINE")),
        "ENGLISH_VARIANT": clean(inp.get("LANGUAGE")),
        "AI_USE": clean(inp.get("AI_USE")),
        "AI_USE_POLICY": None,
        "FOCUS": split_list(inp.get("FOCUS", "")),
        "PREVIOUS_REVIEW_DIR": a.previous_review_dir,
        "AUTHOR_CLAIMS": str(review / "author_claims") if a.mode == "recheck" else None,
        "PERMISSION": known(inp, "PERMISSION", PERMISSIONS),
        "AI_POLICY_CHECKED": yes_no(inp.get("AI_POLICY_CHECKED")),
        "RETENTION": known(inp, "RETENTION", RETENTIONS),
    }
    if rules.exists():
        m = re.search(r"(?im)^.*\bAI\b.*polic.*?(https?://\S+)", rules.read_text(encoding="utf-8"))
        part_a["AI_USE_POLICY"] = m.group(1) if m else None
    return {
        "contract_version": CONTRACT_VERSION,
        "caller": {"skill": "publication-pathfinder", "version": VERSION, "stage": a.stage},
        "mode": a.mode,
        "budget": a.budget,
        "manuscript": {"file": str(a.manuscript), "sha256": ms_hash, "supplementary": a.supplementary or []},
        "reuse": reuse,
        "field_pack": a.field_pack or infer_pack(field),
        "questions_already_answered": True,
        "part_a": part_a,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", required=True, choices=["3B", "4", "4R", "8"])
    ap.add_argument("--mode", required=True, choices=["triage", "standard", "full", "recheck"])
    ap.add_argument("--manuscript", required=True)
    ap.add_argument("--pub", default="pub")
    ap.add_argument("--out", default="review/handoff_in.json")
    ap.add_argument("--review-dir", default="review")
    ap.add_argument("--budget", default="normal", choices=["normal", "economy"])
    ap.add_argument("--field-pack", choices=[p for p, _ in PACKS])
    ap.add_argument("--target-venue")
    ap.add_argument("--triage-venue", help="venue used at the earlier triage (for the reuse rule)")
    ap.add_argument("--previous-review-dir")
    ap.add_argument("--supplementary", nargs="*")
    a = ap.parse_args(argv)
    if not Path(a.manuscript).exists():
        print(f"error: manuscript not found: {a.manuscript}", file=sys.stderr)
        return 2
    doc = build(a)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {a.out} (stage {a.stage}, mode {a.mode}, pack {doc['field_pack']}, reuse {'yes' if doc['reuse']['review_dir'] else 'no'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
