#!/usr/bin/env python3
"""Estimate subagent tokens before a run (words x per-mode factor), calibrated from earlier runs when available.

Usage:
  estimate_cost.py (--words N | --ms review/ms) --mode MODE [--skill orchestrator|pathfinder] [--budget normal|economy]
                   [--metrics path/to/metrics.jsonl ...] [--json]

Factors are tokens per manuscript word. Orchestrator normal: triage 7, standard 57.7 (v2 datapoint: ~41,600 words
used ~2.4M subagent tokens), full 85, recheck 30. Economy runs every Opus agent on Sonnet and uses the standard roster
only, so economy factors are lower and `full` falls back to the standard figure. If a metrics.jsonl holds type=run
records for the same skill, mode and budget, the median of the last three runs replaces the default factor. A run's
factor is (tokens - BASE) / words, so the fixed per-run overhead is not counted twice.
Output is an estimate: say so to the user. Exit 1 on bad input.
"""
import argparse, json, statistics, sys
from pathlib import Path

FACTORS = {
    "orchestrator": {"normal": {"triage": 7, "standard": 57.7, "full": 85, "recheck": 30},
                     "economy": {"triage": 6, "standard": 48, "full": 48, "recheck": 25}},
    "pathfinder": {"normal": {"full": 35, "find": 6, "ready": 20, "pack": 8, "visuals": 10, "respond": 8, "portfolio": 5},
                   "economy": {"full": 28, "find": 5, "ready": 16, "pack": 7, "visuals": 8, "respond": 7, "portfolio": 4}},
}
BASE = {"orchestrator": 30_000, "pathfinder": 60_000}


def calibrated(paths, skill, mode, budget):
    vals = []
    for p in paths:
        pp = Path(p)
        if not pp.exists():
            continue
        for line in pp.read_text(encoding="utf-8-sig").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if not isinstance(r, dict):
                continue
            words, tokens = r.get("words"), r.get("tokens")
            if r.get("type") == "run" and r.get("skill") == skill and r.get("mode") == mode \
                    and r.get("budget", "normal") == budget and isinstance(words, (int, float)) and words > 0 \
                    and isinstance(tokens, (int, float)) and tokens > BASE[skill]:
                vals.append((tokens - BASE[skill]) / words)
    return statistics.median(vals[-3:]) if vals else None


def estimate(words, skill, mode, budget="normal", metrics=()):
    table = FACTORS[skill][budget]
    if mode not in table:
        raise ValueError(f"unknown mode {mode!r} for {skill}: {', '.join(table)}")
    cal = calibrated(metrics, skill, mode, budget)
    f = cal if cal is not None else table[mode]
    tokens = int(words * f + BASE[skill])
    return {"words": words, "skill": skill, "mode": mode, "budget": budget, "tokens_per_word": round(f, 1),
            "calibrated": cal is not None, "tokens_estimate": tokens, "range": [int(tokens * 0.7), int(tokens * 1.4)]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--words", type=int)
    ap.add_argument("--ms", help="ms dir with sections.json (supplements excluded)")
    ap.add_argument("--mode", required=True)
    ap.add_argument("--skill", default="orchestrator", choices=list(FACTORS))
    ap.add_argument("--budget", default="normal", choices=["normal", "economy"])
    ap.add_argument("--metrics", nargs="*", default=[])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        words = a.words
        if words is None and a.ms:
            secs = json.loads((Path(a.ms) / "sections.json").read_text(encoding="utf-8"))
            words = sum(s["words"] for s in secs if s.get("kind") != "supplement")
        if not words:
            raise ValueError("give --words or --ms")
        e = estimate(words, a.skill, a.mode, a.budget, a.metrics)
    except (OSError, ValueError, KeyError) as ex:
        print(f"estimate_cost error: {ex}", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps(e))
    else:
        src = "calibrated from your earlier runs" if e["calibrated"] else "default factor"
        print(f"Estimate: ~{e['tokens_estimate']/1e6:.1f}M subagent tokens (range {e['range'][0]/1e6:.1f}-{e['range'][1]/1e6:.1f}M) "
              f"for {e['words']:,} words, {a.skill} {a.mode}, budget {a.budget} ({e['tokens_per_word']} tokens/word, {src}).")
        if a.budget == "economy":
            print("Economy: Opus agents run on Sonnet, standard roster only; this lowers weekly Opus use most.")
        if a.skill == "orchestrator" and e["tokens_estimate"] > 2_000_000:
            print("Large: offer triage first, standard mode, or chapter by chapter.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
