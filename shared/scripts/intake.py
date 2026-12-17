#!/usr/bin/env python3
"""Manuscript intake: convert to numbered text, split into sections, index, hash, scan placeholders.

Usage:
  intake.py <manuscript> <ms_dir> [--supp FILE ...] [--placeholders "[TBC" ...] [--engine auto|stdlib|pandoc|markitdown]
            [--reuse-from OLD_MS_DIR] [--legacy]

Writes into <ms_dir> (normally review/ms): ms.txt (every line prefixed `L0001| `), sections/NN_slug.txt,
index.md, sections.json (id, title, start_line, end_line, words, sha256), manuscript.sha256 (sha256 of the
original file bytes), anchors.tsv (line | section number | heading), placeholders.md, stats.json.
--legacy writes the v2 ms_stats layout (manuscript.txt, NN_slug.md) instead of ms.txt/sections/.
--reuse-from copies an earlier ms_dir unchanged when its intake_key.json (hashes of the manuscript and supplements,
placeholder markers, --legacy, --engine, intake version) matches this run.
Conversion tries markitdown, pandoc, python-docx / PyMuPDF / pypdf / pdftotext, then a stdlib fallback.
Also importable: Corpus, norm, load_sections used by quote_check, relocate_findings, diff_sections.
Exit code 1 on failure.
"""
import argparse, hashlib, json, re, shutil, subprocess, sys, unicodedata, zipfile
from collections import Counter
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _text import docx_styled_paragraphs  # noqa: E402

INTAKE_VERSION = "3.1.1"  # bump when conversion or counting changes, so --reuse-from re-runs intake

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
SECTION_WORDS = ["abstract", "introduction", "background", "literature", "method", "materials", "results",
                 "findings", "discussion", "conclusion", "limitation", "references", "bibliography",
                 "acknowledg", "declaration", "funding", "ethics", "appendix", "supplement"]
# Letters and digits in any script (Latin, Greek, Cyrillic, Arabic, ...); hyphen/apostrophe compounds count once.
# Scripts written without spaces (Chinese, Japanese) count one "word" per run of characters: use characters there.
WORD_RE = re.compile(r"[^\W_]+(?:[-'\u2019][^\W_]+)*")


# ---------- text helpers ----------
def words(s):
    return len(WORD_RE.findall(s))


def norm(s):
    """Normalise for verbatim matching: unicode, quote marks, dashes, markdown emphasis, whitespace."""
    s = unicodedata.normalize("NFKC", s).replace("\u00ad", "")
    s = s.translate({0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"', 0x2013: "-", 0x2014: "-", 0x2212: "-"})
    s = re.sub(r"[*`]", "", s)
    return " ".join(s.split())


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())


def slugify(t, n=30):
    return re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")[:n] or "section"


# ---------- conversion ----------
def docx_lines(path):
    """Paragraph text (w:t only: tracked deletions and field codes are skipped); a line break starts a new line."""
    try:
        paras = docx_styled_paragraphs(path)
    except ValueError as e:
        raise RuntimeError(str(e)) from None
    out = []
    for sname, text in paras:
        chunks = [c.strip() for c in text.splitlines() if c.strip()]
        if not chunks:
            continue
        m = re.match(r"^heading\s*(\d)", sname, re.I)
        if m:
            chunks[0] = "#" * min(int(m.group(1)), 6) + " " + chunks[0]
        elif sname.lower().startswith("title"):
            chunks[0] = "# " + chunks[0]
        out += chunks
    return out


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[:200])
    return r.stdout


def _markitdown(path):
    from markitdown import MarkItDown  # optional
    return MarkItDown().convert(str(path)).text_content


def _pdf(path, engine):
    if engine in ("auto", "markitdown"):
        try:
            return _markitdown(path)
        except Exception:
            pass
    if shutil.which("pdftotext"):
        try:
            return _run(["pdftotext", "-layout", str(path), "-"])
        except Exception:
            pass
    try:
        import fitz  # PyMuPDF, optional
        return "\n".join(pg.get_text() for pg in fitz.open(str(path)))
    except Exception:
        pass
    try:
        from pypdf import PdfReader  # optional
        return "\n".join(pg.extract_text() or "" for pg in PdfReader(str(path)).pages)
    except Exception:
        pass
    raise RuntimeError("PDF needs markitdown, pdftotext, PyMuPDF or pypdf; export a .docx or .md instead")


def tex_to_md(t):
    t = re.sub(r"(?m)(?<!\\)%.*$", "", t)
    for cmd, lvl in (("section", 1), ("subsection", 2), ("subsubsection", 3), ("chapter", 1)):
        t = re.sub(r"\\%s\*?\{([^}]*)\}" % cmd, lambda m, l=lvl: "\n" + "#" * l + " " + m.group(1) + "\n", t)
    t = re.sub(r"\\title\{([^}]*)\}", r"# \1", t)
    t = re.sub(r"\\begin\{abstract\}", "\n# Abstract\n", t)
    return re.sub(r"\\end\{abstract\}", "", t)


def convert(path, engine="auto"):
    """Return the manuscript as a list of non-empty text lines (headings as `# ` markdown)."""
    p = Path(path)
    suf = p.suffix.lower()
    text = None
    if suf == ".docx":
        if engine in ("auto", "markitdown"):
            try:
                text = _markitdown(p)
            except Exception:
                pass
        if text is None and engine in ("auto", "pandoc") and shutil.which("pandoc"):
            try:
                text = _run(["pandoc", "-f", "docx", "-t", "markdown", "--wrap=none", str(p)])
            except Exception:
                pass
        if text is None:
            return docx_lines(p)
    elif suf == ".pdf":
        text = _pdf(p, engine)
    elif suf == ".tex":
        text = tex_to_md(p.read_text(encoding="utf-8-sig", errors="replace"))
    else:
        text = p.read_text(encoding="utf-8-sig", errors="replace")
    return [l.rstrip() for l in text.splitlines() if l.strip()]


# ---------- structure ----------
def heading_info(line):
    """Return (level, text, number) if the line looks like a heading, else None."""
    m = re.match(r"^(#{1,6})\s+(.*)$", line)
    if m:
        txt = m.group(2).strip()
        num = re.match(r"^(\d+(?:\.\d+)*)\.?\s", txt)
        return len(m.group(1)), txt, num.group(1) if num else ""
    s = re.sub(r"^\d+(\.\d+)*\.?\s*", "", line).strip()
    if len(s) < 60 and not re.search(r"[.;,:]$", s) and any(s.lower().startswith(w) for w in SECTION_WORDS):
        num = re.match(r"^(\d+(?:\.\d+)*)\.?\s", line)
        return 1, line.strip(), num.group(1) if num else ""
    return None


def build_sections(lines, split_level=2):
    """lines: list of text. Returns (sections, anchors). Split at headings of level <= split_level."""
    secs, anchors = [], []
    cur = {"title": "front matter", "start": 1, "number": "", "kind": "main"}
    n_head = 0
    for i, l in enumerate(lines, 1):
        h = heading_info(l)
        if not h:
            continue
        lvl, txt, num = h
        n_head += 1
        anchors.append((i, num or str(len(secs) + 1), txt.lstrip("# ").strip()))
        if lvl <= split_level:
            if i > cur["start"] or cur["title"] != "front matter":
                if i > cur["start"]:
                    cur["end"] = i - 1
                    secs.append(cur)
                cur = {"title": txt, "start": i, "number": num, "kind": "main"}
            else:
                cur.update(title=txt, start=i, number=num)
    cur["end"] = len(lines)
    secs.append(cur)
    return secs, anchors


def section_record(idx, s, lines):
    body = lines[s["start"] - 1:s["end"]]
    text = " ".join(norm(l) for l in body)
    title = s["title"].lstrip("# ").strip()
    return {"id": f"S{idx:02d}", "title": title, "number": s.get("number", ""), "kind": s.get("kind", "main"),
            "start_line": s["start"], "end_line": s["end"], "words": words(text),
            "sha256": sha256_bytes(text.encode("utf8")), "file": f"{idx:02d}_{slugify(title)}"}


def counts(lines, secs):
    full = "\n".join(lines)
    ref = [s for s in secs if re.search(r"reference|bibliograph", s["title"], re.I)]
    ref_lines = lines[ref[0]["start_line"]:ref[0]["end_line"]] if ref else []
    body_lines = [l for i, l in enumerate(lines, 1) if not (ref and ref[0]["start_line"] <= i <= ref[0]["end_line"])]
    ref_years = [int(y) for l in ref_lines for y in re.findall(r"\b((?:19|20)\d{2})\b", l)]
    # Caption: "Figure 1.", "Figure 1A:", "**Figure 2**:", "Table 3 | x", "Figure 4 - x". Not "Figure 2a-c show" or
    # "Table 1-3 summarise" (a hyphen counts only with a space before it).
    cap = re.compile(r"^\W*(?:\*\*)?(Figure|Fig\.?|Table)\s*(\d+)[A-Za-z]?\**(?:\s*[.:|\u2013\u2014]|\s+-)", re.I)
    cites = {}
    for l in body_lines:
        if cap.match(l):
            continue
        for kind, num in re.findall(r"\b(Figure|Fig\.?|Table)\s*(\d+)", l, re.I):
            k = ("Table " if kind.lower().startswith("t") else "Figure ") + num
            cites[k] = cites.get(k, 0) + 1
    captioned = {("Table " if m.group(1).lower().startswith("t") else "Figure ") + m.group(2)
                 for l in lines if (m := cap.match(l))}
    for k in captioned:
        cites.setdefault(k, 0)
    eq = len(re.findall(r"\$\$.+?\$\$", full, re.S)) + len(re.findall(r"\\begin\{(?:equation|align)", full)) \
        + sum(1 for l in lines if re.search(r"\(\d+\)\s*$", l) and re.search(r"[=<>]", l))
    n_refs = sum(1 for l in ref_lines if re.match(r"^\s*(\[\d+\]|\d+[.)]|[A-Z][A-Za-z'-]+,)", l)) or len(ref_lines)
    this_year = date.today().year
    recent = sum(1 for y in ref_years if this_year - y <= 5)
    main = [s for s in secs if s["kind"] == "main" and s not in ref and not re.search(r"appendix|supplement", s["title"], re.I)]
    abs_ = [s for s in secs if s["title"].lower().startswith("abstract")]
    kw = re.search(r"key\s*words?\s*[:\-]\s*(.+)", full, re.I)
    return {"words_main_text": sum(s["words"] for s in main), "words_total": sum(s["words"] for s in secs),
            "abstract_words": abs_[0]["words"] if abs_ else None, "keywords_line": kw.group(1)[:300] if kw else "",
            "figures_distinct": len({k for k in cites if k.startswith("Figure")}),
            "tables_distinct": len({k for k in cites if k.startswith("Table")}),
            "in_text_mentions_excl_captions": dict(sorted(cites.items())), "equations": eq,
            "references": n_refs,
            "in_text_citations": len(re.findall(r"\[\d+(?:\s*[,\u2013-]\s*\d+)*\]", "\n".join(body_lines)))
            + len(re.findall(r"\([A-Z][A-Za-z'-]+(?: et al\.?)?,? (?:19|20)\d{2}[a-z]?\)", "\n".join(body_lines))),
            "reference_years_found": len(ref_years),
            "reference_year_distribution": dict(sorted(Counter(ref_years).items())),
            "share_refs_last_5_years": round(recent / len(ref_years), 2) if ref_years else None}


def placeholders_md(lines, secs, markers):
    if not markers:
        return "# Placeholders\n\nNo PLACEHOLDER_MARKERS supplied.\n"
    rows, total = [], 0
    for s in secs:
        body = "\n".join(lines[s["start_line"] - 1:s["end_line"]])
        c = sum(body.count(m) for m in markers)
        if c:
            rows.append(f"| {s['id']} | {s['title']} | {c} |")
            total += c
    return "\n".join(["# Placeholders", "", f"Markers: {', '.join(markers)}  Total: {total}", "",
                      "| Section | Heading | Count |", "|---|---|---|"] + (rows or ["| - | none found | 0 |"])) + "\n"


def build(src, out, supp=(), markers=(), engine="auto", legacy=False):
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    lines = convert(src, engine)
    if not lines:
        raise RuntimeError("conversion produced no text")
    secs, anchors = build_sections(lines)
    main_n = len(lines)
    for sp in supp:  # supplements appended with a heading; global numbering continues
        extra = convert(sp, engine)
        lines.append(f"# Supplement: {Path(sp).name}")
        lines += extra
    if supp:
        secs, anchors = build_sections(lines)
        for s in secs:
            if s["start"] > main_n:
                s["kind"] = "supplement"
    recs = [section_record(i, s, lines) for i, s in enumerate(secs)]
    numbered = [f"L{i:04d}| {l}" for i, l in enumerate(lines, 1)]
    sha = sha256_file(src)
    (out / ("manuscript.txt" if legacy else "ms.txt")).write_text("\n".join(numbered), encoding="utf-8")
    sdir = out if legacy else out / "sections"
    sdir.mkdir(exist_ok=True)
    remove_previous_sections(out)
    for r in recs:
        (sdir / (r["file"] + (".md" if legacy else ".txt"))).write_text(
            "\n".join(numbered[r["start_line"] - 1:r["end_line"]]), encoding="utf-8")
    st = counts(lines, recs)
    st.update(source=str(src), lines=len(lines), sha256=sha, sections=len(recs))
    md = ["# Manuscript index", "", f"sha256: `{sha}`", "", "| File | Heading | Lines | Words |", "|---|---|---|---|"]
    md += [f"| {r['file']} | {r['title']} | L{r['start_line']:04d}-L{r['end_line']:04d} | {r['words']} |" for r in recs]
    md += ["", "## Counts (script)", "", "```json", json.dumps(st, indent=2), "```",
           "", "Heading detection is heuristic: check that section boundaries look right."]
    (out / "index.md").write_text("\n".join(md), encoding="utf-8")
    (out / "stats.json").write_text(json.dumps(st, indent=2), encoding="utf-8")
    (out / "sections.json").write_text(json.dumps(recs, indent=2), encoding="utf-8")
    (out / "manuscript.sha256").write_text(sha + "\n", encoding="utf-8")
    (out / "anchors.tsv").write_text("line\tsection\theading\n" + "\n".join(f"L{a:04d}\t{n}\t{h}" for a, n, h in anchors) + "\n", encoding="utf-8")
    (out / "placeholders.md").write_text(placeholders_md(lines, recs, list(markers)), encoding="utf-8")
    (out / "intake_key.json").write_text(json.dumps(intake_key(src, supp, markers, legacy, engine), indent=2),
                                         encoding="utf-8")
    return st, recs


def remove_previous_sections(out):
    """Delete the section files an earlier intake listed in sections.json (nothing else in the folder)."""
    out = Path(out)
    try:
        old = load_sections(out)
    except (OSError, ValueError):
        return
    for r in old if isinstance(old, list) else []:
        name = str(r.get("file", "")) if isinstance(r, dict) else ""
        if not re.fullmatch(r"\d\d_[a-z0-9_]+", name):
            continue
        for f in (out / "sections" / f"{name}.txt", out / f"{name}.md"):
            if f.is_file():
                f.unlink()


def intake_key(src, supp=(), markers=(), legacy=False, engine="auto"):
    """Everything that changes intake output: reuse an earlier ms dir only when all of it matches."""
    return {"intake_version": INTAKE_VERSION, "manuscript": sha256_file(src), "supp": [sha256_file(s) for s in supp],
            "placeholders": list(markers), "legacy": bool(legacy), "engine": engine}


def can_reuse(old, src, supp=(), markers=(), legacy=False, engine="auto"):
    """True only if <old>/intake_key.json matches this run (an intake from an older version is never reused)."""
    kf = Path(old) / "intake_key.json"
    try:
        return json.loads(kf.read_text(encoding="utf-8")) == intake_key(src, supp, markers, legacy, engine)
    except (OSError, ValueError):
        return False


# ---------- reading an existing ms dir (used by other scripts) ----------
def load_sections(ms_dir):
    return json.loads((Path(ms_dir) / "sections.json").read_text(encoding="utf-8"))


def load_lines(ms_dir):
    ms = Path(ms_dir)
    f = ms / "ms.txt" if (ms / "ms.txt").exists() else ms / "manuscript.txt"
    out = []
    for raw in f.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^L(\d+)\| ?(.*)$", raw)
        if m:
            out.append((int(m.group(1)), m.group(2)))
    return out


class Corpus:
    """Normalised, searchable view of an ms dir. find() = exact normalised matches; fuzzy() = best near match."""

    def __init__(self, ms_dir):
        self.dir = Path(ms_dir)
        self.lines = load_lines(ms_dir)
        self.sections = load_sections(ms_dir) if (self.dir / "sections.json").exists() else []
        parts, self.starts, pos = [], [], 0
        for n, t in self.lines:
            t = norm(t)
            self.starts.append((pos, n))
            parts.append(t)
            pos += len(t) + 1
        self.text = " ".join(parts)
        self._words = None

    def line_at(self, off):
        lo, hi = 0, len(self.starts) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.starts[mid][0] <= off:
                lo = mid
            else:
                hi = mid - 1
        return self.starts[lo][1]

    def find(self, quote):
        q, res, i = norm(quote), [], 0
        if not q:
            return res
        while (i := self.text.find(q, i)) != -1:
            res.append(self.line_at(i))
            i += 1
        return res

    def section_of(self, line):
        for s in self.sections:
            if s["start_line"] <= line <= s["end_line"]:
                return s
        return None

    def fuzzy(self, quote, threshold=0.8):
        """Return (ratio, line) of the best word-window match, or (0, None)."""
        q = [w.lower() for w in WORD_RE.findall(norm(quote))]
        if len(q) < 3:
            return 0.0, None
        if self._words is None:
            self._words = [(w.lower(), n) for n, t in self.lines for w in WORD_RE.findall(norm(t))]
        ws, qs, L = self._words, set(q), len(q)
        flag = [1 if w in qs else 0 for w, _ in ws]
        cand, run = [], sum(flag[:L])
        for i in range(max(1, len(ws) - L + 1)):
            if i:
                run += flag[i + L - 1] - flag[i - 1] if i + L - 1 < len(ws) else -flag[i - 1]
            if run >= 0.6 * L:
                cand.append((run, i))
        best = (0.0, None)
        for _, i in sorted(cand, reverse=True)[:25]:
            r = SequenceMatcher(None, q, [w for w, _ in ws[i:i + L]], autojunk=False).ratio()
            if r > best[0]:
                best = (r, ws[i][1])
        return (best[0], best[1]) if best[0] >= threshold else (0.0, None)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manuscript")
    ap.add_argument("ms_dir")
    ap.add_argument("--supp", nargs="*", default=[], help="supplementary files appended as supplement sections")
    ap.add_argument("--placeholders", nargs="*", default=[], help="literal placeholder markers, e.g. '[TBC'")
    ap.add_argument("--engine", default="auto", choices=["auto", "stdlib", "pandoc", "markitdown"])
    ap.add_argument("--reuse-from", help="earlier ms dir to copy when the manuscript hash matches")
    ap.add_argument("--legacy", action="store_true", help="v2 ms_stats layout")
    a = ap.parse_args(argv)
    try:
        if a.reuse_from:
            old = Path(a.reuse_from)
            if can_reuse(old, a.manuscript, a.supp, a.placeholders, a.legacy, a.engine):
                if old.resolve() != Path(a.ms_dir).resolve():
                    remove_previous_sections(a.ms_dir)
                    shutil.copytree(old, a.ms_dir, dirs_exist_ok=True)
                print(f"reused {old} (same manuscript, supplements and options); no conversion")
                return 0
            print("manuscript, supplements or options differ, or no earlier intake: full intake")
        st, recs = build(a.manuscript, a.ms_dir, a.supp, a.placeholders, a.engine, a.legacy)
    except (RuntimeError, OSError, zipfile.BadZipFile, ET.ParseError) as e:
        print(f"intake failed: {e}", file=sys.stderr)
        return 1
    print(f"{len(recs)} sections, {st['words_main_text']} words in main text -> {Path(a.ms_dir) / 'index.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
