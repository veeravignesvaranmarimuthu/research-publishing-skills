#!/usr/bin/env python3
"""Reference integrity check against Crossref (standard library only).

For every DOI in the reference list: does it resolve, do title and year match the
manuscript's entry, and has Crossref recorded a retraction, withdrawal, correction or
expression of concern for it? Also reports references without a DOI and recency.

Usage: python ref_check.py MANUSCRIPT(.docx|.md|.txt|.pdf) --out pub/ms/ref_check.md [--offline]
                           [--library my_library.bib|.ris|.json]
--library compares the manuscript's references with the author's reference-manager export (Zotero or
Mendeley: BibTeX, RIS or CSL-JSON; with a Zotero/Mendeley MCP tool, export the library first and pass the file).
It reports references missing from the library, metadata mismatches (title, year, DOI) and library entries
flagged retracted (title starting "RETRACTED", a Retracted tag, note, keyword or extra field). It works with
--offline and never writes to the library.
v3.1: a DOI that Crossref does not know is looked up at DataCite (datasets, Zenodo, OSF, Figshare) before it is
reported as not found; a reference that is a preprint (Crossref type posted-content) is flagged `check`, with the
published version's DOI when Crossref records one (relation is-preprint-of), so the author can cite the version of record.
Set CROSSREF_MAILTO to an email you are happy to share, for Crossref's polite pool (optional).
Never edit references from memory: unresolved items go to the author to check at the source.
"""
import argparse
import datetime
import difflib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _text import read_text  # noqa: E402

DOI_RE = re.compile(r"10\.\d{4,9}/[^\s\"<>\]\)]+", re.I)
HEAD_RE = re.compile(r"^\s*#*\s*(references|reference list|bibliography|works cited|literature cited)\s*$", re.I | re.M)
END_RE = re.compile(r"^\s*#*\s*(appendix|appendices|supplementary|tables?|figure legends)\b", re.I | re.M)
NOTICE_TYPES = {"retraction", "withdrawal", "removal", "expression_of_concern", "correction", "erratum", "corrigendum"}


def ref_block(text):
    m = list(HEAD_RE.finditer(text))
    if not m:
        return text, False
    body = text[m[-1].end():]
    e = END_RE.search(body)
    return (body[:e.start()] if e else body), True


def split_refs(block):
    parts = [p.strip() for p in re.split(r"\n\s*\n|\n(?=\[?\d{1,3}[\].]\s)|\n(?=[A-Z][^\n]{0,80}\(\d{4}[a-z]?\))", block) if p.strip()]
    return [re.sub(r"\s+", " ", p) for p in parts if len(p) > 25]


def clean_doi(d):
    d = d.rstrip(".,;)")
    return urllib.parse.unquote(d)


def get(url, mailto):
    ua = "research-skills-refcheck/3.1" + (f" (mailto:{mailto})" if mailto else "")
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                try:
                    return json.load(r)
                except ValueError as e:  # non-JSON 200 (proxy page, outage notice)
                    raise urllib.error.URLError(f"non-JSON response from {url}") from e
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if e.code == 429:
                time.sleep(2 + attempt * 3)
                continue
            raise
    raise urllib.error.URLError(f"rate-limited (HTTP 429) three times: {url}")


def title_of(entry):
    m = re.search(r"\(\d{4}[a-z]?\)\.?\s*(.+?)\.\s", entry)
    return m.group(1) if m else entry[:150]


def year_of(entry):
    m = re.search(r"\((\d{4})[a-z]?\)", entry) or re.search(r"\b(19|20)\d{2}\b", entry)
    return int(m.group(1) if m.lastindex == 1 and len(m.group(1)) == 4 else m.group(0)[:4]) if m else None


def datacite_record(payload):
    """Title and year from a DataCite /dois/<doi> response, or None."""
    attrs = ((payload or {}).get("data") or {}).get("attributes") or {}
    titles = attrs.get("titles") or []
    if not titles and not attrs.get("doi"):
        return None
    title = (titles[0].get("title") if titles else "") or ""
    year = attrs.get("publicationYear")
    try:
        year = int(year) if year else None
    except (TypeError, ValueError):
        year = None
    return {"title": title, "year": year, "type": (attrs.get("types") or {}).get("resourceTypeGeneral", "")}


def preprint_notes(msg):
    """Notes for a Crossref work that is a preprint: published version DOIs from relation.is-preprint-of."""
    rel = (msg or {}).get("relation") or {}
    published = [r.get("id", "") for r in rel.get("is-preprint-of", []) or [] if r.get("id-type", "doi") == "doi"]
    is_preprint = (msg or {}).get("type") == "posted-content" or (msg or {}).get("subtype") == "preprint"
    if published:
        return [f"preprint; published version recorded: {', '.join(published)} (cite the version of record if it fits)"]
    if is_preprint:
        return ["preprint; no published version recorded in Crossref: check whether one exists"]
    return []


# ---------- reference-manager library (BibTeX, RIS, CSL-JSON) ----------

RETRACT_RE = re.compile(r"\bretract(?:ed|ion)\b|\bwithdrawn\b", re.I)
TITLE_RETRACT_RE = re.compile(r"^\W*(retracted|withdrawn)\b", re.I)


def _norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def _lib_entry(eid, title, year, doi, flag_text):
    doi = (doi or "").strip()
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:\s*)", "", doi, flags=re.I).lower()
    m = re.search(r"(19|20)\d{2}", str(year or ""))
    title = re.sub(r"[{}]", "", title or "").strip()
    retracted = bool(TITLE_RETRACT_RE.search(title) or RETRACT_RE.search(flag_text or ""))
    return {"id": eid, "title": title, "year": int(m.group(0)) if m else None, "doi": doi, "retracted": retracted}


def parse_bibtex(text):
    """Brace-aware BibTeX reader: returns normalised library entries."""
    out, i, n = [], 0, len(text)
    while True:
        i = text.find("@", i)
        if i < 0:
            break
        m = re.compile(r"@(\w+)\s*([{(])").match(text, i)
        if not m:
            i += 1
            continue
        kind = m.group(1).lower()
        j, depth = m.end(), 1
        while j < n and depth:
            c = text[j]
            depth += (c == "{") - (c == "}")
            j += 1
        body = text[m.end():j - 1]
        i = j
        if kind in ("comment", "string", "preamble"):
            continue
        key, _, rest = body.partition(",")
        fields, k = {}, 0
        for fm in re.finditer(r"(\w+)\s*=\s*", rest):
            if fm.start() < k:
                continue
            k = fm.end()
            if k < len(rest) and rest[k] == "{":
                d, e = 1, k + 1
                while e < len(rest) and d:
                    d += (rest[e] == "{") - (rest[e] == "}")
                    e += 1
                val, k = rest[k + 1:e - 1], e
            elif k < len(rest) and rest[k] == '"':
                e = rest.find('"', k + 1)
                e = len(rest) if e < 0 else e
                val, k = rest[k + 1:e], e + 1
            else:
                e = rest.find(",", k)
                e = len(rest) if e < 0 else e
                val, k = rest[k:e].strip(), e
            fields[fm.group(1).lower()] = re.sub(r"\s+", " ", val).strip()
        flag = " ".join(fields.get(x, "") for x in ("note", "keywords", "keyword", "annote", "extra", "tags"))
        out.append(_lib_entry(key.strip(), fields.get("title"), fields.get("year") or fields.get("date"),
                              fields.get("doi"), flag))
    return out


def parse_ris(text):
    out, cur = [], {}
    for ln in text.splitlines():
        m = re.match(r"^([A-Z][A-Z0-9])\s{1,2}-\s?(.*)$", ln)
        if not m:
            continue
        tag, val = m.group(1), m.group(2).strip()
        if tag == "TY":
            cur = {}
        elif tag == "ER":
            flag = " ".join(cur.get(x, "") for x in ("N1", "KW", "M3"))
            out.append(_lib_entry(cur.get("ID") or cur.get("L1") or f"ris{len(out) + 1}",
                                  cur.get("TI") or cur.get("T1"), cur.get("PY") or cur.get("Y1") or cur.get("DA"),
                                  cur.get("DO"), flag))
            cur = {}
        else:
            cur[tag] = (cur[tag] + " " + val) if tag in ("N1", "KW") and tag in cur else cur.get(tag, val)
    return out


def parse_csl(text):
    data = json.loads(text)
    if isinstance(data, dict):
        data = data.get("items") or data.get("references") or [data]
    out = []
    for it in data:
        parts = ((it.get("issued") or {}).get("date-parts") or [[None]])[0]
        flag = " ".join(str(it.get(x, "")) for x in ("note", "keyword", "extra", "tags"))
        if it.get("retracted") is True:
            flag += " retracted"
        out.append(_lib_entry(str(it.get("id", "")), it.get("title"), parts[0] if parts else None, it.get("DOI"), flag))
    return out


def load_library(path):
    p = Path(path)
    text = p.read_text(encoding="utf-8-sig", errors="replace")
    ext = p.suffix.lower()
    if ext in (".json", ".csljson"):
        return parse_csl(text)
    if ext in (".ris", ".txt") and re.search(r"^TY\s+-", text, re.M):
        return parse_ris(text)
    if ext == ".bib" or text.lstrip().startswith("@"):
        return parse_bibtex(text)
    if re.search(r"^TY\s+-", text, re.M):
        return parse_ris(text)
    return parse_csl(text)


def compare_library(refs, lib):
    """refs: manuscript reference strings. Returns dict(missing, mismatches, retracted, matched)."""
    by_doi = {e["doi"]: e for e in lib if e["doi"]}
    missing, mism, matched_ids = [], [], set()
    for r in refs:
        dois = [clean_doi(d).lower() for d in DOI_RE.findall(r)]
        ent, how = None, ""
        for d in dois:
            if d in by_doi:
                ent, how = by_doi[d], "doi"
                break
        title = title_of(r)
        if ent is None:
            nr = _norm(r)
            best, bs = None, 0.0
            for e in lib:
                nt = _norm(e["title"])
                if not nt:
                    continue
                s = 1.0 if len(nt) > 15 and nt in nr else difflib.SequenceMatcher(None, nt, _norm(title)).ratio()
                if s > bs:
                    best, bs = e, s
            if best is not None and bs >= 0.8:
                ent, how = best, "title"
        if ent is None:
            missing.append(r[:160])
            continue
        matched_ids.add(id(ent))
        notes = []
        if how == "doi" and ent["title"]:
            sim = difflib.SequenceMatcher(None, _norm(ent["title"]), _norm(title)).ratio()
            if sim < 0.6 and _norm(ent["title"]) not in _norm(r):
                notes.append(f"title differs: library '{ent['title'][:80]}' (similarity {sim:.2f})")
        ey = year_of(r)
        if ey and ent["year"] and ey != ent["year"]:
            notes.append(f"year {ey} in manuscript, {ent['year']} in library")
        if how == "title" and dois and ent["doi"] and ent["doi"] not in dois:
            notes.append(f"DOI differs: manuscript {dois[0]}, library {ent['doi']}")
        elif dois and not ent["doi"]:
            notes.append("library entry has no DOI")
        elif not dois and ent["doi"]:
            notes.append(f"manuscript entry has no DOI; library has {ent['doi']}")
        if notes:
            mism.append({"entry": r[:140], "library_id": ent["id"], "notes": notes})
    cited_ids = matched_ids
    retracted = [{"id": e["id"], "title": e["title"][:100], "doi": e["doi"], "cited": id(e) in cited_ids}
                 for e in lib if e["retracted"]]
    return {"missing": missing, "mismatches": mism, "retracted": retracted, "n_library": len(lib),
            "matched": len(cited_ids)}


def library_report(cmp):
    out = ["", "## Library comparison (Zotero / Mendeley export)", "",
           f"Library entries: {cmp['n_library']}; manuscript references matched: {cmp['matched']}; "
           f"missing from library: {len(cmp['missing'])}; metadata mismatches: {len(cmp['mismatches'])}; "
           f"flagged retracted in library: {len(cmp['retracted'])}.", "", "### Flagged retracted in the library", ""]
    out += [f"- {r['id']}: {r['title']} ({r['doi'] or 'no DOI'}) - {'CITED in this manuscript' if r['cited'] else 'not cited here'}"
            for r in cmp["retracted"]] or ["None flagged."]
    out += ["", "### In the manuscript but not in the library", ""]
    out += [f"- {m}" for m in cmp["missing"]] or ["None."]
    out += ["", "### Metadata mismatches", ""]
    out += [f"- {m['entry']} [{m['library_id']}]: {'; '.join(m['notes'])}" for m in cmp["mismatches"]] or ["None."]
    out += ["", "The library is read-only here. Fix the library or the manuscript at the source; never from memory."]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manuscript")
    ap.add_argument("--out", required=True)
    ap.add_argument("--offline", action="store_true", help="skip Crossref; report DOIs, gaps and recency only")
    ap.add_argument("--recent-years", type=int, default=5)
    ap.add_argument("--library", help="Zotero/Mendeley export (.bib, .ris, .json CSL-JSON) to compare with")
    a = ap.parse_args(argv)
    mailto = os.environ.get("CROSSREF_MAILTO", "")
    text = read_text(a.manuscript)
    block, found = ref_block(text)
    refs = split_refs(block)
    this_year = datetime.date.today().year
    rows, no_doi, online, net_err = [], [], not a.offline, None
    years = [y for y in (year_of(r) for r in refs) if y]
    for r in refs:
        dois = DOI_RE.findall(r)
        if not dois:
            no_doi.append(r[:140])
            continue
        doi = clean_doi(dois[0])
        row = {"doi": doi, "entry": r[:140], "status": "not checked", "notes": []}
        if online:
            try:
                w = get("https://api.crossref.org/works/" + urllib.parse.quote(doi), mailto)
                if w is None:
                    dc = datacite_record(get("https://api.datacite.org/dois/" + urllib.parse.quote(doi), mailto))
                    if dc is None:
                        row["status"] = "DOI NOT FOUND"
                    else:
                        row["status"] = "ok (DataCite)"
                        sim = difflib.SequenceMatcher(None, dc["title"].lower(), title_of(r).lower()).ratio()
                        if dc["title"] and sim < 0.6:
                            row["status"] = "check"
                            row["notes"].append(f"title differs from DataCite: '{dc['title'][:90]}' (similarity {sim:.2f})")
                        ey = year_of(r)
                        if dc["year"] and ey and abs(dc["year"] - ey) > 1:
                            row["status"] = "check"
                            row["notes"].append(f"year {ey} in manuscript, {dc['year']} in DataCite")
                else:
                    msg = w["message"]
                    ct = (msg.get("title") or [""])[0]
                    sim = difflib.SequenceMatcher(None, ct.lower(), title_of(r).lower()).ratio()
                    yr = (msg.get("issued", {}).get("date-parts") or [[None]])[0][0]
                    row["status"] = "ok"
                    if sim < 0.6:
                        row["status"] = "check"
                        row["notes"].append(f"title differs from Crossref: '{ct[:90]}' (similarity {sim:.2f})")
                    ey = year_of(r)
                    if yr and ey and abs(yr - ey) > 1:
                        row["status"] = "check"
                        row["notes"].append(f"year {ey} in manuscript, {yr} in Crossref")
                    pnotes = preprint_notes(msg)
                    if pnotes:
                        row["status"] = "check" if row["status"] == "ok" else row["status"]
                        row["notes"] += pnotes
                    for rel in msg.get("updated-by", []) or []:
                        t = rel.get("type", "")
                        if t in NOTICE_TYPES:
                            row["status"] = "NOTICE"
                            row["notes"].append(f"{t} notice: {rel.get('DOI', '')}")
                    n = get("https://api.crossref.org/works?filter=updates:" + urllib.parse.quote(doi) + "&rows=20", mailto)
                    for it in (n or {}).get("message", {}).get("items", []):
                        for u in it.get("update-to", []):
                            if u.get("DOI", "").lower() == doi.lower() and u.get("type") in NOTICE_TYPES:
                                row["status"] = "NOTICE"
                                note = f"{u.get('type')} notice: {it.get('DOI')}"
                                if note not in row["notes"]:
                                    row["notes"].append(note)
                time.sleep(0.15)
            except (urllib.error.URLError, OSError) as e:
                online, net_err = False, str(e)[:120]
                row["status"] = "not checked"
        rows.append(row)
    recent = sum(1 for y in years if y >= this_year - a.recent_years)
    out = [f"# Reference check: {Path(a.manuscript).name}", "",
           f"Run {datetime.date.today().isoformat()}. Reference heading found: {'yes' if found else 'NO (whole text scanned)'}.",
           f"References detected: {len(refs)}; with DOI: {len(rows)}; without DOI: {len(no_doi)}.",
           f"Published in the last {a.recent_years} years: {recent} of {len(years)} with a year ({(100 * recent / len(years)) if years else 0:.0f}%)."]
    if net_err:
        out.append(f"\n**Crossref not reachable ({net_err}). DOIs were NOT verified; rerun where api.crossref.org is reachable.**")
    elif a.offline:
        out.append("\n**Offline run: DOIs were not verified.**")
    flag = [r for r in rows if r["status"] in ("DOI NOT FOUND", "check", "NOTICE")]
    out += ["", "## Needs the author's attention", ""]
    if flag:
        out += ["| Status | DOI | Entry | Notes |", "|---|---|---|---|"]
        out += [f"| {r['status']} | {r['doi']} | {r['entry'].replace('|', '/')} | {'; '.join(r['notes'])} |" for r in flag]
    else:
        out.append("None flagged." if online and not a.offline else "Not checked online.")
    out += ["", "## References without a DOI", ""] + [f"- {x}" for x in no_doi] + [
        "", "Check each at the source. Many books, standards, laws and reports have no DOI; journal articles usually do.",
        "", "## All DOIs", "", "| Status | DOI |", "|---|---|"] + [f"| {r['status']} | {r['doi']} |" for r in rows]
    lib_note = ""
    if a.library:
        cmp = compare_library(refs, load_library(a.library))
        out += library_report(cmp)
        lib_note = (f" Library: {len(cmp['missing'])} missing, {len(cmp['mismatches'])} mismatches, "
                    f"{len(cmp['retracted'])} retracted-flagged.")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(out) + "\n", encoding="utf8")
    print(f"{len(refs)} refs, {len(rows)} DOIs, {len(flag)} flagged, {len(no_doi)} without DOI -> {a.out}" + (" [Crossref unreachable]" if net_err else "") + lib_note)


if __name__ == "__main__":
    main()
