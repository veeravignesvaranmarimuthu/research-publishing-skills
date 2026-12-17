"""Shared text extraction for ref_check and overlap_check (standard library only).

read_text(path) returns plain text. .docx: only visible text runs (w:t), with tabs and line breaks kept; tracked
deletions and field codes (Zotero/EndNote ADDIN JSON) are skipped. .pdf: pdftotext (poppler). Anything else is read
as UTF-8. Raises SystemExit with a readable message when the file cannot be converted.
"""
from __future__ import annotations

import shutil
import subprocess
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


MARKS = {W + "tab": "\t", W + "br": "\n", W + "cr": "\n", W + "noBreakHyphen": "-", W + "softHyphen": ""}


def docx_styled_paragraphs(path: str | Path) -> list[tuple[str, str]]:
    """(style id, visible text) per top-level paragraph. Text-box paragraphs nested inside a paragraph are read once,
    as part of the outer one. w:tab -> tab, w:br/w:cr -> newline. Raises ValueError for an unreadable .docx."""
    try:
        with zipfile.ZipFile(path) as z:
            root = ET.fromstring(z.read("word/document.xml"))
    except (zipfile.BadZipFile, KeyError, ET.ParseError) as e:
        raise ValueError(f"{path}: not a readable .docx ({e!r})") from e
    nested = {id(q) for p in root.iter(W + "p") for q in p.iter(W + "p") if q is not p}
    out = []
    for p in root.iter(W + "p"):
        if id(p) in nested:
            continue
        st = p.find(f"{W}pPr/{W}pStyle")
        style = st.get(W + "val", "") if st is not None else ""
        parts = [(el.text or "") if el.tag == W + "t" else MARKS[el.tag] for el in p.iter()
                 if el.tag == W + "t" or el.tag in MARKS]
        out.append((style, "".join(parts)))
    return out


def docx_paragraphs(path: str | Path) -> list[str]:
    try:
        return [text for _, text in docx_styled_paragraphs(path)]
    except ValueError as e:
        raise SystemExit(str(e)) from e


def read_text(path: str | Path) -> str:
    p = Path(path)
    suf = p.suffix.lower()
    if suf == ".docx":
        return "\n".join(docx_paragraphs(p))
    if suf == ".pdf":
        if not shutil.which("pdftotext"):
            raise SystemExit("PDF needs pdftotext (poppler); export the manuscript as .docx instead.")
        r = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True,
                           encoding="utf-8", errors="replace")
        if r.returncode:
            raise SystemExit(f"pdftotext failed on {p}: {r.stderr.strip()[:200]}")
        return r.stdout
    return p.read_text(encoding="utf-8-sig", errors="replace")
