#!/usr/bin/env python3
"""Rank vetted journals by the author's priorities and write a shortlist with a submission cascade.

Input CSV columns (missing ones are treated as unknown):
  journal, fit (High/Medium/Low), verdict (safe/doubtful/avoid), tier (Ambitious/Realistic/Safe),
  quartile (Q1-Q4), apc_usd (number; 0 = no fee), weeks_to_first_decision, indexed_required (yes/no),
  open_access (yes/no), evidence (URLs)
Usage:
  python score_shortlist.py pub/journals/vetted.csv --out pub/out/journal_shortlist
        [--weights fit=40,quartile=20,fee=15,speed=10,oa=10,index=5] [--max-apc 2000]
        [--goals pub/inputs.md]
Weights: defaults, then presets from the author's ranked GOALS in inputs.md (--goals), then --weights
overrides (explicit always wins). The weights actually used are printed and written to the .md file.
Goal presets: each ranked goal raises its criterion (rank 1: +20, 2: +12, 3: +6); no fee budget
(BUDGET_FOR_FEES: none) sets fee=30 and, unless --max-apc is given, a ceiling of 0.
Writes <out>.csv and <out>.md. Scores rank options; they are NOT acceptance probabilities.
"""
import argparse, csv, re

DEFAULT = {"fit": 40, "quartile": 20, "fee": 15, "speed": 10, "oa": 10, "index": 5}
GOAL_BOOST = (20, 12, 6)
# keyword (regex, lower-case text) -> criterion
GOAL_KEYS = [
    (r"scopus|web of science|\bwos\b|medline|index", "index"),
    (r"quartile|\bq[1-4]\b|impact factor|\bjif\b|prestig|top[- ]tier", "quartile"),
    (r"speed|fast|quick|decision|turnaround|deadline", "speed"),
    (r"fee|apc|free|no cost|low cost|afford|cheap", "fee"),
    (r"open access|\boa\b|diamond|plan s", "oa"),
    (r"audience|readership|specific|scope|fit", "fit"),
]


def parse_weights(s):
    out = {}
    for kv in filter(None, (s or "").split(",")):
        k, v = kv.split("=")
        if k.strip() not in DEFAULT:
            raise SystemExit(f"unknown weight '{k.strip()}'; use {','.join(DEFAULT)}")
        out[k.strip()] = float(v)
    return out


def goal_text(path):
    """Return (goals_text, budget_text) from an inputs.md in Part A form (KEY: value, continuation lines indented)."""
    txt = open(path, encoding="utf-8").read()
    def grab(key):
        m = re.search(r"^\s*[-*]?\s*\**" + key + r"[^:\n]*:\**\s*(.*(?:\n(?:[ \t]+|\s*\d[.)]|\s*[-*]\s).*)*)", txt, re.I | re.M)
        return m.group(1).strip() if m else ""
    return grab("GOALS"), grab("BUDGET_FOR_FEES")


def weights_from_goals(goals, budget=""):
    """Preset weights from ranked goals text (comma, semicolon, newline or '1.' separated) and fee budget text."""
    w = dict(DEFAULT)
    items = [x.strip().lower() for x in re.split(r"[;\n]|,(?![^()]*\))|\|\s*|\s>\s|\d[.)]\s", goals or "") if x.strip()]
    rank = 0
    for it in items:
        hit = [crit for pat, crit in GOAL_KEYS if re.search(pat, it)]
        if hit:
            for crit in hit:  # one goal may name several criteria (e.g. "Scopus Q1-Q2")
                if rank < len(GOAL_BOOST):
                    w[crit] += GOAL_BOOST[rank]
            rank += 1
    b = (budget or "").strip().lower()
    no_fee = bool(re.match(r"^(none|no\b|nil|0\b|zero|can.?t pay|no budget)", b))
    if no_fee:
        w["fee"] = max(w["fee"], 30)
    return w, no_fee


def budget_ceiling(budget):
    """Numeric USD ceiling from a budget text ('up to USD 1500', '$1,500'), 0 for none, else None."""
    b = (budget or "").strip().lower()
    if re.match(r"^(none|no\b|nil|0\b|zero)", b):
        return 0.0
    m = re.search(r"(?:usd|us\$|\$)\s*([\d,]+(?:\.\d+)?)|([\d,]+(?:\.\d+)?)\s*usd", b)
    if m:
        return float((m.group(1) or m.group(2)).replace(",", ""))
    return None


def num(x):
    try:
        return float(re.sub(r"[^\d.]", "", str(x)))
    except ValueError:
        return None


def part_scores(r, max_apc):
    fit = {"high": 1.0, "medium": 0.55, "low": 0.1}.get(str(r.get("fit", "")).strip().lower(), 0.3)
    q = {"q1": 1.0, "q2": 0.75, "q3": 0.45, "q4": 0.2}.get(str(r.get("quartile", "")).strip().lower(), 0.3)
    apc = num(r.get("apc_usd"))
    fee = 0.5 if apc is None else max(0.0, 1 - apc / max_apc) if max_apc else (1.0 if apc == 0 else 0.5)
    wk = num(r.get("weeks_to_first_decision"))
    speed = 0.5 if wk is None else max(0.0, min(1.0, 1 - (wk - 2) / 16))
    yes = lambda k: str(r.get(k, "")).strip().lower() in ("yes", "y", "true", "1")
    return {"fit": fit, "quartile": q, "fee": fee, "speed": speed,
            "oa": 1.0 if yes("open_access") else 0.3, "index": 1.0 if yes("indexed_required") else 0.0}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv"); ap.add_argument("--out", default="journal_shortlist")
    ap.add_argument("--weights", default="", help="e.g. fit=40,quartile=20,fee=15,speed=10,oa=10,index=5")
    ap.add_argument("--goals", default="", help="pub/inputs.md: derive weights from the ranked GOALS")
    ap.add_argument("--max-apc", type=float, default=None, help="fee ceiling in USD (default 3000, or from BUDGET_FOR_FEES)")
    a = ap.parse_args()
    w, source, max_apc = dict(DEFAULT), "defaults", a.max_apc
    if a.goals:
        g, b = goal_text(a.goals)
        w, _ = weights_from_goals(g, b)
        source = "goals preset from " + a.goals
        if max_apc is None:
            max_apc = budget_ceiling(b)
    if a.weights:
        w.update(parse_weights(a.weights)); source += " + --weights"
    if max_apc is None:
        max_apc = 3000.0
    a.max_apc = max_apc
    print(f"Weights used ({source}): " + ", ".join(f"{k}={v:g}" for k, v in w.items()) + f"; fee ceiling {max_apc:g}")
    rows, removed = [], []
    for r in csv.DictReader(open(a.csv, encoding="utf-8")):
        verdict = str(r.get("verdict", "")).strip().lower()
        apc = num(r.get("apc_usd"))
        if verdict == "avoid":
            removed.append((r.get("journal"), "vetting verdict: avoid")); continue
        if str(r.get("indexed_required", "")).strip().lower() in ("no", "n", "false", "0"):
            removed.append((r.get("journal"), "not indexed where required")); continue
        if apc is not None and apc > a.max_apc:
            removed.append((r.get("journal"), f"fee {apc:.0f} above limit {a.max_apc:.0f}")); continue
        ps = part_scores(r, a.max_apc)
        r["score"] = round(sum(ps[k] * w.get(k, 0) for k in ps) / sum(w.values()) * 100, 1)
        if verdict == "doubtful":
            r["score"] = round(r["score"] * 0.7, 1); r["note"] = "doubtful: confirm before choosing"
        rows.append(r)
    rows.sort(key=lambda r: r["score"], reverse=True)
    cascade = {}
    for r in rows:
        t = str(r.get("tier", "Realistic")).strip().title() or "Realistic"
        if r.get("note"):
            continue
        cascade.setdefault(t, r)
    fields = list(rows[0].keys()) if rows else ["journal", "score"]
    with open(a.out + ".csv", "w", newline="", encoding="utf-8") as f:
        dw = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore"); dw.writeheader(); dw.writerows(rows)
    md = ["# Journal shortlist", "", f"Weights ({source}): {w}; fee ceiling USD {max_apc:g}. Scores rank options for you; they are not acceptance chances.", "",
          "## Suggested submission order (cascade)", ""]
    for i, t in enumerate(["Ambitious", "Realistic", "Safe"], 1):
        r = cascade.get(t)
        md.append(f"{i}. **{t}:** " + (f"{r['journal']} (score {r['score']}, fit {r.get('fit','?')}, "
                                       f"{r.get('quartile','?')}, fee {r.get('apc_usd','?')})" if r else "none in list"))
    md += ["", "## Ranked list", "", "| # | Journal | Score | Fit | Tier | Quartile | Fee USD | Weeks to decision | Note |",
           "|---|---|---|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        md.append(f"| {i} | {r.get('journal','')} | {r['score']} | {r.get('fit','')} | {r.get('tier','')} | "
                  f"{r.get('quartile','')} | {r.get('apc_usd','')} | {r.get('weeks_to_first_decision','')} | {r.get('note','')} |")
    if removed:
        md += ["", "## Removed", ""] + [f"- {j}: {why}" for j, why in removed]
    open(a.out + ".md", "w", encoding="utf-8").write("\n".join(md) + "\n")
    print(f"{len(rows)} ranked, {len(removed)} removed -> {a.out}.md")


if __name__ == "__main__":
    main()
