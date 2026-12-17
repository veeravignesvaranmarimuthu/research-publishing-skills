#!/usr/bin/env python3
"""Convert a manuscript to numbered text, split by headings, and write an index with counts.

Usage: python ms_stats.py <manuscript.docx|.md|.txt|.pdf|.tex> <out_dir>
Backward compatible v2 layout in <out_dir>: manuscript.txt, NN_slug.md, index.md, stats.json.
New in v3: also sections.json (id, title, start_line, end_line, words, sha256) and manuscript.sha256.
Thin wrapper over intake.py (`intake.py --legacy`). Standard library only for .docx/.md/.txt;
PDF needs pdftotext, PyMuPDF or pypdf.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import intake


def main():
    if len(sys.argv) != 3 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(sys.argv) == 2 else 1
    return intake.main([sys.argv[1], sys.argv[2], "--legacy"])


if __name__ == "__main__":
    sys.exit(main())
