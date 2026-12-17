import claim_language as cl


def test_categories_detected():
    lines = ["L0001| Smoking causes the effect we report.", "L0002| This proves the model is optimal.",
             "L0003| Results were significant.", "L0004| Results were significant (p < 0.01)."]
    hits = cl.scan_lines(lines, "03_results")
    cats = {(h["line"], h["category"]) for h in hits}
    assert ("L0001", "causal") in cats
    assert ("L0002", "proof") in cats and ("L0002", "superlative") in cats
    assert ("L0003", "significance") in cats
    assert ("L0004", "significance") not in cats


def test_references_section_skipped(tmp_path):
    sec = tmp_path / "sections"
    sec.mkdir()
    (sec / "09_references.txt").write_text("L0100| This proves everything.", encoding="utf-8")
    (sec / "02_methods.txt").write_text("L0010| Exposure leads to harm.", encoding="utf-8")
    hits = cl.scan(tmp_path)
    assert [h["section"] for h in hits] == ["02_methods"]


def test_missing_sections_errors(tmp_path):
    assert cl.main(["--ms", str(tmp_path)]) == 1
