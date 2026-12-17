#!/usr/bin/env python3
"""Weighted score totals, decision rule and readiness (SKILL rubric; CONTRACT.md readiness rule).

Usage:
  score_totals.py --scores review/out/scores.json [--findings review/adjudicated.jsonl] [--mode full]
                  [--no-narrower-claim] [--no-venue-fit] [--few-moderate 3] [--sensitivity 20] [--write]

scores.json: {"skill_revision": "3.1", "rubric": "r2" | "r2-proposal", "as_it_stands": {<criterion>: {"score": 1-5|null, "label": ..., "why": ...}},
"excluding_pending": {...}}. A criterion value may also be a bare number; null / "N/A" is excluded and weights are
renormalised. Total = sum(score/5 x weight) / sum(weights used) x 100, one decimal.
Decision (open findings only): Reject = no venue fit, or a fatal flaw (Critical + X) with no narrower claim;
Reject and resubmit = any open Critical with fix cost X; Major revision = any Critical, 3+ Major, or a Major whose fix
cost is not T; Minor revision = 1-2 Major all T, or more than --few-moderate Moderate; else Accept.
Readiness (open + pending = unresolved): Not ready if any unresolved Critical or decision Reject / Reject and resubmit;
Ready after P1 if any unresolved Major or decision Major revision; else Ready. Triage mode: null.
--write stores totals, decision_suggested, decision_after_p1, readiness_suggested and counts in scores.json.
The decision is a suggestion: the Adjudicator may deviate by one step with a reason. Never an acceptance probability.
Rubrics (v3.1): scores.json "rubric" selects the weights: "r2" (journal articles, theses, reports; default) or
"r2-proposal" (research and grant proposals; criteria in adjudication-rubric.md).
--sensitivity P re-computes each total with every criterion weight moved up and down by P% (one at a time) and reports
the lowest and highest total: it shows how much the number depends on the chosen weights. Decision and readiness come
from severities, not totals, so they do not change.
Exit 1 on bad input.
"""
import argparse, json, re, sys
from pathlib import Path

WEIGHTS = {"Importance of research problem": 5, "Novelty": 10, "Literature foundation": 5, "Research gap": 5,
           "Objectives / research questions": 5, "Methodological rigour": 11, "Technical validity": 10,
           "Statistical / analytical rigour": 7, "Validation / verification": 8, "Results": 7, "Discussion": 5,
           "Reproducibility": 6, "Figures / tables": 3, "Conclusions": 4, "Scientific writing": 3,
           "Flow and readability": 3, "Overall contribution": 3}
PROPOSAL_WEIGHTS = {"Significance and importance": 15, "Innovation": 12, "Aims and objectives": 8,
                    "Literature and rationale": 8, "Approach and methods": 18, "Feasibility and preliminary data": 10,
                    "Rigour and reproducibility plan": 8, "Evaluation and outcomes": 6, "Team and environment": 5,
                    "Timeline and resources": 4, "Broader impacts and translation": 4, "Writing and clarity": 2}
RUBRICS = {"r2": WEIGHTS, "r2-proposal": PROPOSAL_WEIGHTS}


def weights_for(rubric=None):
    r = (rubric or "r2").strip()
    if r not in RUBRICS:
        raise ValueError(f"unknown rubric {r!r}; expected one of {list(RUBRICS)}")
    return RUBRICS[r]


def canon(name, weights=None):
    weights = weights or WEIGHTS
    keys = {re.sub(r"[^a-z]", "", k.lower()): k for k in weights}
    k = re.sub(r"[^a-z]", "", name.lower())
    if not k:
        raise ValueError(f"criterion name {name!r} has no letters")
    if k in keys:
        return keys[k]
    # tolerate short names such as "Objectives" or "Statistics": a unique prefix match, else a unique 8-letter stem
    hits = {v for kk, v in keys.items() if kk.startswith(k) or k.startswith(kk)}
    if not hits and len(k) >= 5:
        hits = {v for kk, v in keys.items() if kk[:8] == k[:8] or kk[:len(k) - 1] == k[:-1]}
    if len(hits) == 1:
        return hits.pop()
    raise ValueError(f"unknown criterion {name!r}; expected one of {list(weights)}")


def _scored(column, weights):
    out = []
    for name, v in column.items():
        s = v.get("score") if isinstance(v, dict) else v
        if s in (None, "N/A", "NA", "n/a"):
            continue
        s = float(s)
        if not 1 <= s <= 5:
            raise ValueError(f"score for {name!r} must be 1-5, got {s}")
        c = canon(name, weights)
        if c in {x for x, _ in out}:
            raise ValueError(f"criterion {c!r} is scored twice (check names such as {name!r})")
        out.append((c, s))
    return out


def _weighted(scored, weights):
    num = sum(s / 5 * weights[c] for c, s in scored)
    den = sum(weights[c] for c, _ in scored)
    return round(num / den * 100, 1) if den else None


def total(column, weights=None):
    weights = weights or WEIGHTS
    return _weighted(_scored(column, weights), weights)


def sensitivity(column, weights, pct):
    """Lowest and highest total when each used criterion's weight moves by +/- pct% (one at a time)."""
    if not 0 < pct < 100:
        raise ValueError(f"--sensitivity must be between 0 and 100 (exclusive), got {pct}")
    scored = _scored(column, weights)
    if not scored:
        return None
    totals = []
    for c, _ in scored:
        for f in (1 - pct / 100, 1 + pct / 100):
            w = dict(weights)
            w[c] = weights[c] * f
            totals.append(_weighted(scored, w))
    return {"pct": pct, "min": min(totals), "max": max(totals), "base": _weighted(scored, weights)}


def decide(findings, no_narrower=False, no_venue_fit=False, few_moderate=3):
    op = [f for f in findings if f.get("status", "open") == "open"]
    crit = [f for f in op if f.get("severity") == "Critical"]
    maj = [f for f in op if f.get("severity") == "Major"]
    mod = [f for f in op if f.get("severity") == "Moderate"]
    fatal = [f for f in crit if f.get("fix_cost") == "X"]
    if no_venue_fit or (fatal and no_narrower):
        return "Reject"
    if fatal:
        return "Reject and resubmit"
    if crit or len(maj) >= 3 or any(f.get("fix_cost") != "T" for f in maj):
        return "Major revision"
    if maj or len(mod) > few_moderate:
        return "Minor revision"
    return "Accept"


def readiness(findings, decision):
    unres = [f for f in findings if f.get("status", "open") in ("open", "pending")]
    if any(f.get("severity") == "Critical" for f in unres) or decision in ("Reject", "Reject and resubmit"):
        return "Not ready"
    if any(f.get("severity") == "Major" for f in unres) or decision == "Major revision":
        return "Ready after P1"
    return "Ready"


def counts(findings):
    c = {"critical": 0, "major": 0, "moderate": 0, "minor": 0}
    for f in findings:
        if f.get("status", "open") in ("open", "pending") and str(f.get("severity", "")).lower() in c:
            c[str(f["severity"]).lower()] += 1
    return c


def compute(scores, findings, mode="full", sensitivity_pct=None, **kw):
    weights = weights_for(scores.get("rubric"))
    cols = [k for k in ("as_it_stands", "excluding_pending") if k in scores]
    res = {"totals": {k: total(scores[k], weights) for k in cols}}
    if sensitivity_pct:
        res["sensitivity"] = {k: sensitivity(scores[k], weights, sensitivity_pct) for k in cols}
    if mode == "triage":
        res.update(decision_suggested=None, decision_after_p1=None, readiness_suggested=None)
    else:
        d = decide(findings, **kw)
        after = [f for f in findings if f.get("severity") not in ("Critical", "Major")]
        res.update(decision_suggested=d, decision_after_p1=decide(after, **kw), readiness_suggested=readiness(findings, d))
    res["counts"] = counts(findings)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scores", required=True)
    ap.add_argument("--findings", help="adjudicated.jsonl (default: next to scores: ../adjudicated.jsonl)")
    ap.add_argument("--mode", default="full")
    ap.add_argument("--no-narrower-claim", action="store_true")
    ap.add_argument("--no-venue-fit", action="store_true")
    ap.add_argument("--few-moderate", type=int, default=3)
    ap.add_argument("--sensitivity", type=float, metavar="PCT", help="weight sensitivity, e.g. 20 for +/-20%%")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    try:
        sp = Path(a.scores)
        scores = json.loads(sp.read_text(encoding="utf-8"))
        fp = Path(a.findings) if a.findings else sp.parent.parent / "adjudicated.jsonl"
        findings = [json.loads(l) for l in fp.read_text(encoding="utf-8").splitlines() if l.strip()] if fp.exists() else []
        res = compute(scores, findings, a.mode, sensitivity_pct=a.sensitivity, no_narrower=a.no_narrower_claim, no_venue_fit=a.no_venue_fit,
                      few_moderate=a.few_moderate)
        if a.write:
            scores.update(res)
            sp.write_text(json.dumps(scores, indent=2, ensure_ascii=False), encoding="utf-8")
    except (OSError, ValueError, KeyError) as e:
        print(f"score_totals error: {e}", file=sys.stderr)
        return 1
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
