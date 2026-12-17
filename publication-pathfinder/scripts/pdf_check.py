#!/usr/bin/env python3
"""Check a submission PDF against simple journal or conference limits: page count, page size, embedded fonts.

Usage:
  pdf_check.py FILE.pdf [--max-pages N] [--page-size A4|Letter] [--require-embedded] [--json]

Uses, in order: poppler's `pdfinfo` and `pdffonts` if on PATH; the `pypdf` package if installed; otherwise a
standard-library scan of the PDF objects (page count and font embedding are then approximate and the report says so).
The venue-templates add-on (`validate_format.py`) can do more; this script covers the common checks without it.
Exit 1 if a limit is broken or a font is not embedded with --require-embedded; 2 if the file cannot be read; else 0.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import zlib
from pathlib import Path

SIZES_PT = {"A4": (595.0, 842.0), "Letter": (612.0, 792.0)}
TOLERANCE_PT = 3.0


def via_poppler(path: Path) -> dict | None:
    if not (shutil.which("pdfinfo") and shutil.which("pdffonts")):
        return None
    run = dict(capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    info = subprocess.run(["pdfinfo", str(path)], **run)
    pm = re.search(r"^Pages:\s+(\d+)", info.stdout, re.M)
    if info.returncode or not pm:
        return None
    pages = int(pm.group(1))
    m = re.search(r"^Page size:\s+([\d.]+) x ([\d.]+) pts", info.stdout, re.M)
    size = (float(m.group(1)), float(m.group(2))) if m else None
    fres = subprocess.run(["pdffonts", str(path)], **run)
    if fres.returncode:
        return None
    fonts = []
    for row in fres.stdout.splitlines()[2:]:
        parts = row.split()
        if len(parts) >= 7:  # name type... encoding emb sub uni object-number generation
            emb = parts[-5]
            fonts.append({"name": parts[0], "embedded": emb == "yes"})
    return {"method": "poppler", "pages": pages, "size_pt": size, "fonts": fonts, "approximate": False}


def via_pypdf(path: Path) -> dict | None:
    try:
        from pypdf import PdfReader  # optional dependency
    except ImportError:
        return None
    r = PdfReader(str(path))
    box = r.pages[0].mediabox if r.pages else None
    size = (float(box.width), float(box.height)) if box is not None else None
    fonts: dict[str, bool] = {}
    for page in r.pages:
        res = page.get("/Resources") or {}
        for _, ref in ((res.get("/Font") or {}).items()):
            f = ref.get_object()
            if f.get("/Subtype") == "/Type0" and f.get("/DescendantFonts"):
                f = f["/DescendantFonts"][0].get_object()  # CID fonts keep the descriptor here
            desc = f.get("/FontDescriptor")
            desc = desc.get_object() if desc is not None else {}
            emb = any(k in desc for k in ("/FontFile", "/FontFile2", "/FontFile3")) or f.get("/Subtype") == "/Type3"
            name = str(f.get("/BaseFont", "?"))
            fonts[name] = fonts.get(name, False) or emb
    return {"method": "pypdf", "pages": len(r.pages), "size_pt": size,
            "fonts": [{"name": k.lstrip("/"), "embedded": v} for k, v in fonts.items()], "approximate": False}


def via_stdlib(path: Path) -> dict:
    data = path.read_bytes()
    chunks = [data]
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        try:
            chunks.append(zlib.decompress(m.group(1)))
        except zlib.error:
            continue
    blob = b"\n".join(chunks)
    pages = len(re.findall(rb"/Type\s*/Page(?!s)", blob))
    m = re.search(rb"/MediaBox\s*\[\s*([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s+([\d.\-]+)\s*\]", blob)
    size = (float(m.group(3)) - float(m.group(1)), float(m.group(4)) - float(m.group(2))) if m else None
    names = set(re.findall(rb"/BaseFont\s*/([A-Za-z0-9+\-_,]+)", blob))
    embedded_count = len(re.findall(rb"/FontFile[23]?\b", blob))
    fonts = [{"name": n.decode("latin-1"), "embedded": None} for n in sorted(names)]
    return {"method": "stdlib", "pages": pages, "size_pt": size, "fonts": fonts, "approximate": True,
            "font_files_found": embedded_count}


def inspect(path: Path) -> dict:
    """Try each backend in turn; a backend that fails on this file falls through to the next."""
    for backend in (via_poppler, via_pypdf):
        try:
            res = backend(path)
        except Exception:  # noqa: BLE001 - corrupt or encrypted file, unexpected tool output: try the next backend
            res = None
        if res:
            return res
    return via_stdlib(path)


def evaluate(res: dict, max_pages: int | None, page_size: str | None, require_embedded: bool) -> list[str]:
    problems = []
    if max_pages is not None and res["pages"] == 0:
        problems.append("page count could not be read: check the page limit by hand")
    if max_pages is not None and res["pages"] > max_pages:
        problems.append(f"{res['pages']} pages, limit {max_pages}")
    if page_size and not res.get("size_pt"):
        problems.append(f"page size could not be read: check {page_size} by hand")
    if page_size and res.get("size_pt"):
        w, h = SIZES_PT[page_size]
        sw, sh = sorted(res["size_pt"])
        if abs(sw - w) > TOLERANCE_PT or abs(sh - h) > TOLERANCE_PT:
            problems.append(f"page size {res['size_pt'][0]:.0f} x {res['size_pt'][1]:.0f} pt is not {page_size}")
    if require_embedded:
        if res["approximate"]:
            if res["fonts"] and res.get("font_files_found", 0) < len(res["fonts"]):
                problems.append(f"{len(res['fonts'])} fonts but {res.get('font_files_found', 0)} embedded font files "
                                "(approximate: confirm with pdffonts or the journal's PDF check)")
        else:
            missing = [f["name"] for f in res["fonts"] if f["embedded"] is False]
            if missing:
                problems.append("fonts not embedded: " + ", ".join(sorted(set(missing))))
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pdf")
    ap.add_argument("--max-pages", type=int)
    ap.add_argument("--page-size", choices=sorted(SIZES_PT))
    ap.add_argument("--require-embedded", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    path = Path(a.pdf)
    try:
        if path.read_bytes()[:5] != b"%PDF-":
            raise ValueError("not a PDF file")
        res = inspect(path)
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        print(f"pdf_check error: {e}", file=sys.stderr)
        return 2
    problems = evaluate(res, a.max_pages, a.page_size, a.require_embedded)
    res["problems"] = problems
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        size = f"{res['size_pt'][0]:.0f} x {res['size_pt'][1]:.0f} pt" if res.get("size_pt") else "unknown"
        print(f"{path.name}: {res['pages']} pages, {size}, {len(res['fonts'])} fonts (method: {res['method']}"
              + (", approximate" if res["approximate"] else "") + ")")
        for p in problems:
            print(f"PROBLEM: {p}")
        if not problems:
            print("No problems against the limits given.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
