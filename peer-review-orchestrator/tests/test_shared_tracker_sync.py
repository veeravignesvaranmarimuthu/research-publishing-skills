import csv
import json

import tracker_sync


def _items(tmp_path):
    p = tmp_path / "items.jsonl"
    rows = [{"id": "MAJ-1", "severity": "Major", "priority": "P1", "quote": "secret manuscript text",
             "location": "2.1 Methods", "issue": "x", "action": "y", "status": "open"}]
    p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return p


def _header(path):
    with open(path, newline="", encoding="utf-8") as f:
        return next(csv.reader(f))


def test_export_keeps_quote_by_default(tmp_path):
    out = tmp_path / "t.csv"
    tracker_sync.export(_items(tmp_path), out)
    assert "quote" in _header(out)


def test_export_no_quotes_drops_manuscript_text(tmp_path):
    out = tmp_path / "t.csv"
    tracker_sync.export(_items(tmp_path), out, no_quotes=True)
    assert "quote" not in _header(out)
    assert "secret manuscript text" not in out.read_text(encoding="utf-8")


def test_cli_no_quotes(tmp_path):
    out = tmp_path / "t.csv"
    assert tracker_sync.main(["export", "--items", str(_items(tmp_path)), "--out", str(out), "--no-quotes"]) in (0, None)
    assert "quote" not in _header(out)


def test_formula_cells_are_neutralised(tmp_path):
    p = tmp_path / "items.jsonl"
    p.write_text(json.dumps({"id": "MIN-1", "issue": "=HYPERLINK(\"x\")", "action": "-fix"}), encoding="utf-8")
    out = tmp_path / "t.csv"
    tracker_sync.export(p, out)
    text = out.read_text(encoding="utf-8")
    assert "'=HYPERLINK" in text and "'-fix" in text
