#!/usr/bin/env python3
"""Run metrics: log one line per agent, then summarise into run_log.md.

Usage:
  metrics.py log <run_dir> --agent NAME --model M [--tokens N] [--seconds S | --minutes M] [--stage N] [--effort E] [--files F ...]
  metrics.py summary <run_dir> [--run-log FILE] [--words N] [--skill orchestrator|pathfinder] [--mode M] [--budget B]
                     [--tracker roadmap.csv] [--json] [--no-append]

`log` appends to <run_dir>/metrics.jsonl (type=agent). `summary` totals tokens and minutes, then appends one line to
run_log.md (default <run_dir>/run_log.md) and a type=run record to metrics.jsonl (used by estimate_cost.py to calibrate).
Orchestrator: open/pending findings by severity (adjudicated.jsonl or out/adjudicated.jsonl, else ledger/*.jsonl;
the same rule handoff.py uses) and % REFUTED per lens from verify/batch_*.jsonl. Pathfinder: items per priority from --tracker (CSV with a `priority` column).
Tokens are the subagent tokens reported by the Agent tool result. `summary` skips a run_log line identical to the last one
and a type=run record identical to the last one (re-running it does not skew calibration; changed findings still log).
"""
import argparse, csv, glob, json, os, sys, time
from collections import Counter
from pathlib import Path

SEV = ("Critical", "Major", "Moderate", "Minor")
OPEN_STATUSES = ("open", "pending")


def read_jsonl(p, warn=True):
    """JSON objects, one per line. Malformed or non-object lines are skipped with a warning on stderr."""
    out, bad = [], 0
    for line in Path(p).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            bad += 1
            continue
        if isinstance(rec, dict):
            out.append(rec)
        else:
            bad += 1
    if bad and warn:
        print(f"metrics warning: skipped {bad} malformed line(s) in {p}", file=sys.stderr)
    return out


def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else 0


def severity_counts(items):
    """Open or pending findings per severity (lower-case keys), case-insensitive on severity and status."""
    c = {s.lower(): 0 for s in SEV}
    for i in items:
        if str(i.get("status") or "open").lower() in OPEN_STATUSES:
            k = str(i.get("severity", "")).lower()
            if k in c:
                c[k] += 1
    return c


def log(d, agent, model, tokens=0, seconds=0.0, stage=None, effort=None, files=()):
    Path(d).mkdir(parents=True, exist_ok=True)
    rec = {"type": "agent", "ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "agent": agent, "model": model, "effort": effort,
           "stage": stage, "tokens": int(tokens or 0), "seconds": round(float(seconds or 0), 1), "files": list(files)}
    with open(Path(d) / "metrics.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


def findings(d):
    d = Path(d)
    for c in (d / "adjudicated.jsonl", d / "out" / "adjudicated.jsonl"):
        if c.exists():
            return read_jsonl(c), "adjudicated"
    items = []
    for f in sorted(glob.glob(str(d / "ledger" / "*.jsonl"))):
        items += read_jsonl(f)
    return items, "ledger"


def refuted_by_lens(d):
    d = Path(d)
    lens_of = {}
    for f in glob.glob(str(d / "ledger" / "*.jsonl")):
        for it in read_jsonl(f):
            lens_of[it.get("id")] = it.get("lens") or str(it.get("id", "")).split("-")[0]
    tot, ref = Counter(), Counter()
    for f in glob.glob(str(d / "verify" / "batch_*.jsonl")):
        for v in read_jsonl(f):
            lens = lens_of.get(v.get("id")) or str(v.get("id", "")).split("-")[0]
            tot[lens] += 1
            ref[lens] += v.get("verdict") == "REFUTED"
    return {l: round(100 * ref[l] / tot[l]) for l in sorted(tot)}, sum(ref.values())


def summarize(d, skill="orchestrator", tracker=None):
    d = Path(d)
    ag = [r for r in read_jsonl(d / "metrics.jsonl") if r.get("type") == "agent"] if (d / "metrics.jsonl").exists() else []
    out = {"agents": len(ag), "tokens": sum(num(r.get("tokens")) for r in ag),
           "minutes": round(sum(num(r.get("seconds")) for r in ag) / 60, 1)}
    if skill == "orchestrator":
        items, src = findings(d)
        c = severity_counts(items)
        out["findings_by_severity"] = {s: c[s.lower()] for s in SEV}
        out["findings_source"] = src
        pct, n = refuted_by_lens(d)
        out["refuted_pct_by_lens"], out["refuted"] = pct, n
    else:
        tr = Path(tracker) if tracker else None
        if tr is None:
            for c in (d / "out" / "roadmap.csv", d / "roadmap.csv"):
                if c.exists():
                    tr = c
                    break
        cnt = Counter()
        if tr and tr.exists():
            with open(tr, newline="", encoding="utf-8-sig") as f:
                cnt = Counter((r.get("priority") or "?") for r in csv.DictReader(f))
        out["items_by_priority"] = dict(sorted(cnt.items()))
    return out


def line_of(s, extra=""):
    parts = [time.strftime("%Y-%m-%d"), "run metrics" + (f" ({extra})" if extra else ""),
             f"tokens={s['tokens']:,}", f"minutes={s['minutes']}", f"agents={s['agents']}"]
    if "findings_by_severity" in s:
        parts.append("findings " + "/".join(f"{k[:3]}={v}" for k, v in s["findings_by_severity"].items()))
        parts.append("refuted% " + (", ".join(f"{k}={v}" for k, v in s["refuted_pct_by_lens"].items()) or "n/a"))
    else:
        parts.append("items " + (", ".join(f"{k}={v}" for k, v in s["items_by_priority"].items()) or "n/a"))
    return "- " + " | ".join(parts)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("log"); s.add_argument("dir"); s.add_argument("--agent", required=True); s.add_argument("--model", required=True)
    s.add_argument("--tokens", type=int, default=0); s.add_argument("--seconds", type=float); s.add_argument("--minutes", type=float)
    s.add_argument("--stage"); s.add_argument("--effort"); s.add_argument("--files", nargs="*", default=[])
    s = sp.add_parser("summary"); s.add_argument("dir"); s.add_argument("--run-log"); s.add_argument("--words", type=int)
    s.add_argument("--skill", default="orchestrator", choices=["orchestrator", "pathfinder"]); s.add_argument("--mode", default="")
    s.add_argument("--budget", default="normal"); s.add_argument("--tracker"); s.add_argument("--json", action="store_true")
    s.add_argument("--no-append", action="store_true")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "log":
            secs = a.seconds if a.seconds is not None else (a.minutes or 0) * 60
            print(json.dumps(log(a.dir, a.agent, a.model, a.tokens, secs, a.stage, a.effort, a.files)))
            return 0
        s = summarize(a.dir, a.skill, a.tracker)
        if a.json:
            print(json.dumps(s))
        else:
            print(line_of(s, a.mode))
        if not a.no_append:
            words = a.words
            sj = Path(a.dir) / "ms" / "sections.json"
            if words is None and sj.exists():
                words = sum(x["words"] for x in json.loads(sj.read_text(encoding="utf-8")) if x.get("kind") != "supplement")
            rec = {"type": "run", "skill": a.skill, "mode": a.mode, "budget": a.budget, "words": words,
                   "tokens": s["tokens"], "minutes": s["minutes"]}
            mj = Path(a.dir) / "metrics.jsonl"
            runs = [r for r in read_jsonl(mj, warn=False) if r.get("type") == "run"] if mj.exists() else []
            rl = Path(a.run_log) if a.run_log else Path(a.dir) / "run_log.md"
            line = line_of(s, a.mode)
            prev = rl.read_text(encoding="utf-8").splitlines() if rl.exists() else []
            if not prev or prev[-1] != line:  # same day, same numbers: already logged
                with open(rl, "a", encoding="utf-8") as f:
                    f.write(line + "\n")
            if not runs or runs[-1] != rec:
                with open(mj, "a", encoding="utf-8") as f:
                    f.write(json.dumps(rec) + "\n")
        return 0
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"metrics error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
