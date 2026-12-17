#!/usr/bin/env python3
"""Handoff contract v1 between publication-pathfinder and peer-review-orchestrator.

Usage:
  handoff.py validate-in  review/handoff_in.json [--check-hash]
  handoff.py validate-out review/out/handoff_out.json
  handoff.py write-out --review-dir review --mode M --status complete|stopped_at_gate|partial
                       [--gate continue|stop-recommended] [--gate-reason TEXT] [--reporting-guideline TEXT]
                       [--skill-version 3.1] [--decision D] [--readiness R] [--out FILE]
  handoff.py reuse-check review/handoff_in.json [--current-sha SHA] [--target-venue V]

validate-*: stdlib mini-validator for the two JSON Schemas (type, required, properties, enum, pattern, items) plus
the major-version check (only 1.x accepted). --check-hash also compares manuscript.sha256 with the file on disk.
write-out: builds handoff_out.json from <review-dir> (out/scores.json for decision and readiness; open/pending findings
from adjudicated.jsonl or out/adjudicated.jsonl, else ledger/*.jsonl, as metrics.py counts them; metrics.jsonl for
run_metrics; existing out/ files) and validates it before writing.
--check-hash fails if manuscript.file is missing; a relative path is read from the handoff file's folder.
reuse-check: applies the reuse rule; prints JSON {reuse, skip_stages, rerun_stage2, reason}.
Schemas are found next to this script, in ../references/handoff/, or in shared/handoff/. Exit 1 on invalid input.
"""
import argparse, hashlib, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import metrics as _m  # noqa: E402  (same folder; shared finding rules)
CONTRACT_MAJOR = "1"
TYPES = {"string": str, "object": dict, "array": list, "boolean": bool, "null": type(None),
         "integer": int, "number": (int, float)}


def find_schema(name):
    for d in (HERE, HERE.parent / "references" / "handoff", HERE.parent.parent / "shared" / "references" / "handoff"):
        if (d / name).exists():
            return json.loads((d / name).read_text(encoding="utf-8"))
    raise FileNotFoundError(f"{name} not found beside handoff.py or in references/handoff/")


def _is(v, t):
    if t == "integer" and isinstance(v, bool):
        return False
    return isinstance(v, TYPES[t]) and not (t in ("number",) and isinstance(v, bool))


def validate(v, sch, path="$"):
    errs = []
    t = sch.get("type")
    if t is not None:
        ts = t if isinstance(t, list) else [t]
        if not any(_is(v, x) for x in ts):
            return [f"{path}: expected {'|'.join(ts)}, got {type(v).__name__}"]
    if "enum" in sch and v not in sch["enum"]:
        errs.append(f"{path}: {v!r} not in {sch['enum']}")
    if "pattern" in sch and isinstance(v, str) and not re.search(sch["pattern"], v):
        errs.append(f"{path}: {v!r} does not match {sch['pattern']}")
    if isinstance(v, dict):
        for r in sch.get("required", []):
            if r not in v:
                errs.append(f"{path}: missing required field {r!r}")
        for k, sub in sch.get("properties", {}).items():
            if k in v:
                errs += validate(v[k], sub, f"{path}.{k}")
    if isinstance(v, list) and "items" in sch:
        for i, x in enumerate(v):
            errs += validate(x, sch["items"], f"{path}[{i}]")
    return errs


def check_file(path, schema_name, label):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        return None, [f"cannot read {path}: {e}"]
    errs = []
    ver = str(data.get("contract_version", "")) if isinstance(data, dict) else ""
    if ver.split(".")[0] != CONTRACT_MAJOR:
        errs.append(f"contract_version {ver!r}: only major version {CONTRACT_MAJOR} is supported; update the "
                    "skill that wrote this file (or the one reading it)")
    errs += validate(data, find_schema(schema_name))
    return data, errs


def count_findings(items):
    return _m.severity_counts(items)


def read_jsonl(p):
    return _m.read_jsonl(p)  # objects only; malformed lines skipped with a warning


def resolve_beside(p, anchor_file):
    """A relative path as given if it exists from the current folder, else relative to the anchor file's folder."""
    p = Path(p)
    if p.is_absolute() or p.exists():
        return p
    return Path(anchor_file).resolve().parent / p


def write_out(a):
    rd = Path(a.review_dir)
    out = rd / "out"
    scores = json.loads((out / "scores.json").read_text(encoding="utf-8")) if (out / "scores.json").exists() else {}
    items, _src = _m.findings(rd)
    counts = count_findings(items)
    sha = (rd / "ms" / "manuscript.sha256").read_text(encoding="utf-8").strip() if (rd / "ms" / "manuscript.sha256").exists() else ""
    verify_n = 0
    for f in (rd / "verify").glob("batch_*.jsonl") if (rd / "verify").exists() else []:
        verify_n += sum(1 for r in read_jsonl(f) if r.get("verdict") == "REFUTED")
    counts["refuted"] = verify_n
    triage = a.mode == "triage"
    decision = a.decision or scores.get("decision_suggested") or None
    readiness = None if triage else (a.readiness or scores.get("readiness_suggested"))
    if triage:
        decision = None
    names = {"triage_report": "triage_report.md", "review_report": "review_report.md", "scores": "scores.json",
             "action_tracker": "action_tracker.csv", "cover_letter_points": "cover_letter_points.md",
             "summary_for_authors": "summary_for_authors.md", "recheck_report": "recheck_report.md"}
    files = {k: (str(out / v) if (out / v).exists() else None) for k, v in names.items()}
    run_metrics = None
    if (rd / "metrics.jsonl").exists():
        try:
            ms_ = _m.summarize(rd)
            run_metrics = {"tokens": ms_["tokens"], "minutes": ms_["minutes"]}
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"handoff warning: run_metrics left empty ({e})", file=sys.stderr)
    doc = {"contract_version": "1.1", "producer": {"skill": "peer-review-orchestrator", "version": a.skill_version},
           "mode": a.mode, "manuscript_sha256": sha, "status": a.status, "decision": decision,
           "readiness_suggested": readiness, "reporting_guideline": a.reporting_guideline, "counts": counts,
           "recheck": scores.get("recheck"), "files": files, "run_metrics": run_metrics}
    if a.gate:
        doc["gate"] = {"result": a.gate, "reason": a.gate_reason}
    errs = validate(doc, find_schema("handoff_out.schema.json"))
    if errs:
        return None, errs
    dest = Path(a.out) if a.out else out / "handoff_out.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    return dest, []


def reuse_check(path, current_sha=None, target_venue=None):
    data, errs = check_file(path, "handoff_in.schema.json", "in")
    if errs:
        return {"reuse": False, "reason": "invalid handoff: " + "; ".join(errs)}
    r = data.get("reuse") or {}
    sha = current_sha or data["manuscript"]["sha256"]
    if not r.get("review_dir") or r.get("manuscript_sha256") != sha:
        return {"reuse": False, "reason": "no earlier review for this hash: full intake", "skip_stages": []}
    review_dir = resolve_beside(r["review_dir"], path)
    if not review_dir.exists():
        return {"reuse": False, "reason": f"review_dir {r['review_dir']} not found: full intake", "skip_stages": []}
    venue = target_venue or data["part_a"].get("TARGET_VENUE")
    rerun2 = venue != r.get("target_venue_at_triage")
    return {"reuse": True, "review_dir": str(review_dir), "skip_stages": [0, 1] + ([] if rerun2 else [2]),
            "rerun_stage2": rerun2, "reuse_files": ["ms/", "map.md", "triage.md", "ledger/T.jsonl"],
            "reason": "hash matches" + ("; venue changed since triage: re-run Stage 2" if rerun2 else "")}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("validate-in"); s.add_argument("file"); s.add_argument("--check-hash", action="store_true")
    sp.add_parser("validate-out").add_argument("file")
    s = sp.add_parser("write-out"); s.add_argument("--review-dir", required=True); s.add_argument("--mode", required=True)
    s.add_argument("--status", required=True, choices=["complete", "stopped_at_gate", "partial"])
    s.add_argument("--gate", choices=["continue", "stop-recommended"]); s.add_argument("--gate-reason")
    s.add_argument("--reporting-guideline"); s.add_argument("--skill-version", default="3.1")
    s.add_argument("--decision"); s.add_argument("--readiness"); s.add_argument("--out")
    s = sp.add_parser("reuse-check"); s.add_argument("file"); s.add_argument("--current-sha"); s.add_argument("--target-venue")
    a = ap.parse_args(argv)
    try:
        if a.cmd in ("validate-in", "validate-out"):
            data, errs = check_file(a.file, "handoff_in.schema.json" if a.cmd == "validate-in" else "handoff_out.schema.json", a.cmd)
            if not errs and a.cmd == "validate-in" and a.check_hash:
                f = resolve_beside(data["manuscript"]["file"], a.file)
                if not f.is_file():
                    errs.append(f"--check-hash: manuscript.file {data['manuscript']['file']!r} not found")
                elif hashlib.sha256(f.read_bytes()).hexdigest() != data["manuscript"]["sha256"]:
                    errs.append("manuscript.sha256 does not match the file on disk")
            for e in errs:
                print("INVALID:", e, file=sys.stderr)
            if not errs:
                print("OK")
            return 1 if errs else 0
        if a.cmd == "write-out":
            dest, errs = write_out(a)
            for e in errs:
                print("INVALID:", e, file=sys.stderr)
            if errs:
                return 1
            print(f"wrote {dest} (validated)")
            return 0
        res = reuse_check(a.file, a.current_sha, a.target_venue)
        print(json.dumps(res))
        return 0
    except (OSError, ValueError, KeyError) as e:
        print(f"handoff error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
