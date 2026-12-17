#!/usr/bin/env python3
"""Find candidate journals for a manuscript from OpenAlex (all publishers) and enrich them with DOAJ.

How it works: for each short search phrase, it finds recent articles in OpenAlex that match, counts
which journals published them, then looks up each journal's open access status, fee (APC), DOAJ
listing and citation statistics. Journals that publish many papers on your phrases rank higher.

Usage:
  python journal_finder.py --profile pub/profile.md --out pub/journals/candidates.csv
  python journal_finder.py -q "gait analysis running" -q "knee joint loading" --out candidates.csv
Options: --years 5  --top 40  --oa-only  --max-apc 1500  --offline-json saved.json (testing)

OpenAlex needs a free API key since Feb 2026: get one at openalex.org, then set the environment
variable OPENALEX_API_KEY (Windows PowerShell:  $env:OPENALEX_API_KEY="your-key").
Phrases are sent to OpenAlex and DOAJ: use short general phrases, never confidential text.
Standard library only (Python 3.9+). Quartiles and impact factors are NOT in these APIs:
check them on scimagojr.com and JCR during vetting.
"""
import argparse, csv, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from datetime import date

OA = "https://api.openalex.org"
DOAJ = "https://doaj.org/api/search/journals/"
UA = {"User-Agent": "publication-pathfinder/1.0 (journal finder script)"}


def get_json(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and i < tries - 1:
                time.sleep(2 * (i + 1)); continue
            if e.code in (401, 403):
                sys.exit(f"Access refused by {urllib.parse.urlparse(url).netloc} ({e.code}). "
                         "For OpenAlex, set OPENALEX_API_KEY (see the top of this script).")
            if e.code == 404:
                return None
            raise
        except urllib.error.URLError as e:
            if i < tries - 1:
                time.sleep(2); continue
            sys.exit(f"Network error reaching {url.split('?')[0]}: {e.reason}")


def oa_url(path, params):
    key = os.environ.get("OPENALEX_API_KEY")
    if key:
        params["api_key"] = key
    return f"{OA}{path}?{urllib.parse.urlencode(params)}"


def phrases_from_profile(path):
    text = open(path, encoding="utf-8").read()
    m = re.search(r"#+\s*search phrases?[^\n]*\n(.*?)(\n#|\Z)", text, re.I | re.S)
    block = m.group(1) if m else ""
    out = [re.sub(r"^[\-\*\d\.\)\s]+", "", l).strip().strip('"') for l in block.splitlines()]
    return [p for p in out if p][:15]


def journals_for_phrase(phrase, years):
    since = f"{date.today().year - years}-01-01"
    url = oa_url("/works", {"search": phrase, "group_by": "primary_location.source.id",
                            "filter": f"from_publication_date:{since},type:article|review"})
    data = get_json(url) or {}
    res = {}
    for g in data.get("group_by", []):
        key = g.get("key") or ""
        if key and "unknown" not in key:
            res[key.rsplit("/", 1)[-1]] = (g.get("key_display_name", ""), int(g.get("count", 0)))
    return res


def source_details(sid):
    return get_json(oa_url(f"/sources/{sid}", {})) or {}


def doaj_record(issns):
    for issn in issns or []:
        d = get_json(DOAJ + urllib.parse.quote(f"issn:{issn}"))
        if d and d.get("results"):
            return d["results"][0].get("bibjson", {})
    return {}


def collect(phrases, years, top, live=True, offline=None):
    if offline:
        return offline
    tally = {}
    for p in phrases:
        for sid, (name, n) in journals_for_phrase(p, years).items():
            t = tally.setdefault(sid, {"name": name, "matched_works": 0, "phrases_hit": 0, "phrases": []})
            t["matched_works"] += n; t["phrases_hit"] += 1; t["phrases"].append(p)
        time.sleep(0.2)
    ranked = sorted(tally.items(), key=lambda kv: (kv[1]["phrases_hit"], kv[1]["matched_works"]), reverse=True)[:top]
    rows = []
    for sid, t in ranked:
        s = source_details(sid)
        if s.get("type") not in (None, "journal"):
            continue
        dj = doaj_record(s.get("issn") or ([s["issn_l"]] if s.get("issn_l") else []))
        apc = dj.get("apc", {}) if dj else {}
        stats = s.get("summary_stats") or {}
        rows.append({
            "journal": s.get("display_name") or t["name"],
            "issn_l": s.get("issn_l") or "",
            "publisher": s.get("host_organization_name") or "",
            "phrases_hit": t["phrases_hit"], "matched_recent_works": t["matched_works"],
            "is_oa_journal": s.get("is_oa"), "in_doaj": bool(dj) or s.get("is_in_doaj"),
            "apc_usd_openalex": s.get("apc_usd"),
            "doaj_has_apc": apc.get("has_apc") if dj else "",
            "doaj_apc_max": "; ".join(f"{m.get('price')} {m.get('currency')}" for m in apc.get("max", [])) if dj else "",
            "doaj_weeks_to_publication": dj.get("publication_time_weeks", "") if dj else "",
            "doaj_review": ", ".join((dj.get("editorial") or {}).get("review_process", [])) if dj else "",
            "h_index": stats.get("h_index"), "2yr_mean_citedness": stats.get("2yr_mean_citedness"),
            "scopus_flag_openalex": s.get("is_indexed_in_scopus", ""),
            "homepage": s.get("homepage_url") or "",
            "openalex_id": sid, "matched_phrases": " | ".join(t["phrases"]),
            "source": "OpenAlex+DOAJ", "checked": date.today().isoformat(),
            "verify": "quartile, JIF, indexing, fee on official sites",
        })
        time.sleep(0.2)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile"); ap.add_argument("-q", "--query", action="append", default=[])
    ap.add_argument("--out", required=True); ap.add_argument("--years", type=int, default=5)
    ap.add_argument("--top", type=int, default=40); ap.add_argument("--oa-only", action="store_true")
    ap.add_argument("--max-apc", type=float); ap.add_argument("--offline-json")
    a = ap.parse_args()
    phrases = a.query + (phrases_from_profile(a.profile) if a.profile else [])
    offline = json.load(open(a.offline_json, encoding="utf-8")) if a.offline_json else None
    if not phrases and not offline:
        sys.exit("No search phrases. Add a '## Search phrases' list to the profile or pass -q.")
    rows = collect(phrases, a.years, a.top, offline=offline)
    if a.oa_only:
        rows = [r for r in rows if r["is_oa_journal"] or r["in_doaj"]]
    if a.max_apc is not None:
        rows = [r for r in rows if not isinstance(r["apc_usd_openalex"], (int, float)) or r["apc_usd_openalex"] <= a.max_apc]
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    if not rows:
        sys.exit("No journals found. Try broader phrases (2-4 words) or more years.")
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} journals from {len(phrases)} phrases -> {a.out}")


if __name__ == "__main__":
    main()
