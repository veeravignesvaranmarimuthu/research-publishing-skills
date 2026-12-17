"""Regression tests for _text.py and intake.py (shared; synced into both skills)."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest

import _text
import intake

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def make_docx(path: Path, body: str) -> Path:
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f"<w:document {NS}><w:body>{body}</w:body></w:document>")
    return path


def para(inner: str, style: str = "") -> str:
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
    return f"<w:p>{ppr}{inner}</w:p>"


def run(text: str) -> str:
    return f'<w:r><w:t xml:space="preserve">{text}</w:t></w:r>'


TRICKY = para(run("a") + "<w:r><w:tab/></w:r>" + run("b &amp;lt; c")
              + "<w:r><w:delText>DELETED</w:delText></w:r>"
              + '<w:r><w:instrText>ADDIN ZOTERO_ITEM {"x":1}</w:instrText></w:r>'
              + "<w:r><w:br/></w:r>" + run("second line"))


def test_text_docx_skips_deletions_and_field_codes(tmp_path: Path) -> None:
    txt = _text.read_text(make_docx(tmp_path / "m.docx", TRICKY))
    assert "DELETED" not in txt and "ZOTERO" not in txt
    assert "a\tb &lt; c\nsecond line" in txt  # entity decoded once, tab and break kept


def test_text_bad_docx_is_a_clear_error(tmp_path: Path) -> None:
    bad = tmp_path / "x.docx"
    bad.write_bytes(b"not a zip")
    with pytest.raises(SystemExit, match="not a readable .docx"):
        _text.read_text(bad)
    empty = tmp_path / "e.docx"
    with zipfile.ZipFile(empty, "w") as z:
        z.writestr("other.xml", "<x/>")
    with pytest.raises(SystemExit):
        _text.read_text(empty)


def test_intake_docx_lines_breaks_and_headings(tmp_path: Path) -> None:
    p = make_docx(tmp_path / "m.docx", para(run("Methods"), "Heading1") + TRICKY)
    lines = intake.docx_lines(p)
    assert lines[0] == "# Methods"
    assert lines[1] == "a\tb &lt; c" and lines[2] == "second line"


def test_intake_docx_without_document_xml(tmp_path: Path) -> None:
    p = tmp_path / "e.docx"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("other.xml", "<x/>")
    with pytest.raises(RuntimeError, match="document.xml"):
        intake.docx_lines(p)


@pytest.mark.parametrize("text,n", [("Привет мир это тест", 4), ("Αυτό είναι ένα", 3),
                                     ("well-known author's work", 3), ("a × b", 2), ("snake_case word", 3)])
def test_word_count_any_script(text: str, n: int) -> None:
    assert intake.words(text) == n


def test_caption_with_letter_suffix_and_bold() -> None:
    lines = ["# Results", "Figure 1A. Caption of the panel.", "**Figure 2**: second caption",
             "As Figure 2 shows, things.", "# References"]
    secs, _ = intake.build_sections(lines)
    recs = [intake.section_record(i, s, lines) for i, s in enumerate(secs)]
    mentions = intake.counts(lines, recs)["in_text_mentions_excl_captions"]
    assert mentions == {"Figure 1": 0, "Figure 2": 1}  # Figure 1 has a caption but is never cited


def test_reintake_removes_stale_section_files(tmp_path: Path) -> None:
    src = tmp_path / "m.md"
    src.write_text("# Intro\ntext\n# Methods\nmore\n# Results\nend\n", encoding="utf-8")
    out = tmp_path / "ms"
    intake.build(src, out)
    n_before = len(list((out / "sections").glob("*.txt")))
    src.write_text("# Intro\ntext only\n", encoding="utf-8")
    intake.build(src, out)
    n_after = len(list((out / "sections").glob("*.txt")))
    assert n_after < n_before and n_after == len(intake.load_sections(out))


def test_reuse_requires_same_supplements_and_options(tmp_path: Path) -> None:
    src = tmp_path / "m.md"
    src.write_text("# Intro\ntext [TBC]\n", encoding="utf-8")
    supp = tmp_path / "s.md"
    supp.write_text("# S1\nsupp\n", encoding="utf-8")
    old = tmp_path / "old"
    intake.build(src, old, supp=[supp], markers=["[TBC"])
    assert intake.can_reuse(old, src, [supp], ["[TBC"])
    assert not intake.can_reuse(old, src, [], ["[TBC"])
    assert not intake.can_reuse(old, src, [supp], [])
    assert not intake.can_reuse(old, src, [supp], ["[TBC"], legacy=True)
    supp.write_text("# S1\nchanged\n", encoding="utf-8")
    assert not intake.can_reuse(old, src, [supp], ["[TBC"])


def test_reuse_never_trusts_an_intake_without_key(tmp_path: Path) -> None:
    src = tmp_path / "m.md"
    src.write_text("# Intro\ntext\n", encoding="utf-8")
    old = tmp_path / "old"
    intake.build(src, old)
    assert intake.can_reuse(old, src)
    assert not intake.can_reuse(old, src, engine="pandoc")
    (old / "intake_key.json").unlink()  # pre-3.1 intake: counted with older rules
    assert not intake.can_reuse(old, src)


def test_reuse_into_same_folder_is_a_no_op(tmp_path: Path) -> None:
    src = tmp_path / "m.md"
    src.write_text("# Intro\ntext\n", encoding="utf-8")
    ms = tmp_path / "ms"
    intake.build(src, ms)
    assert intake.main([str(src), str(ms), "--reuse-from", str(ms)]) == 0


def test_reuse_clears_stale_sections_in_target(tmp_path: Path) -> None:
    big, small = tmp_path / "big.md", tmp_path / "small.md"
    big.write_text("# A\na\n# B\nb\n# C\nc\n", encoding="utf-8")
    small.write_text("# A\nonly\n", encoding="utf-8")
    target, old = tmp_path / "ms", tmp_path / "old"
    intake.build(big, target)
    intake.build(small, old)
    assert intake.main([str(small), str(target), "--reuse-from", str(old)]) == 0
    assert len(list((target / "sections").glob("*.txt"))) == len(intake.load_sections(target))


def test_legacy_reintake_keeps_unrelated_files(tmp_path: Path) -> None:
    src = tmp_path / "m.md"
    src.write_text("# Intro\ntext\n# Methods\nmore\n", encoding="utf-8")
    out = tmp_path / "ms"
    intake.build(src, out, legacy=True)
    notes = out / "01_notes.md"
    notes.write_text("mine", encoding="utf-8")
    src.write_text("# Intro\nonly\n", encoding="utf-8")
    intake.build(src, out, legacy=True)
    assert notes.exists()
    assert {f.name for f in out.glob("[0-9][0-9]_*.md")} - {"01_notes.md"} == \
        {r["file"] + ".md" for r in intake.load_sections(out)}


def test_bom_markdown_keeps_first_heading(tmp_path: Path) -> None:
    src = tmp_path / "m.md"
    src.write_bytes("\ufeff# Title\n# Methods\ntext\n".encode("utf-8"))
    assert intake.convert(src)[0] == "# Title"


def test_caption_regex_does_not_swallow_ranges() -> None:
    lines = ["# Results", "Figure 2a-c show the trend.", "Table 1-3 summarise results.",
             "Figure 4 - Caption with spaced dash", "Table 5 | caption", "# References"]
    secs, _ = intake.build_sections(lines)
    recs = [intake.section_record(i, s, lines) for i, s in enumerate(secs)]
    m = intake.counts(lines, recs)["in_text_mentions_excl_captions"]
    assert m["Figure 2"] == 1 and m["Table 1"] == 1 and m["Figure 4"] == 0 and m["Table 5"] == 0


def test_textbox_paragraph_read_once_and_nonbreaking_hyphen(tmp_path: Path) -> None:
    inner = para(run("box text"))
    outer = para(run("non") + "<w:r><w:noBreakHyphen/></w:r>" + run("linear ")
                 + f"<w:r><w:txbxContent>{inner}</w:txbxContent></w:r>")
    txt = _text.read_text(make_docx(tmp_path / "m.docx", outer))
    assert txt.count("box text") == 1 and "non-linear" in txt
