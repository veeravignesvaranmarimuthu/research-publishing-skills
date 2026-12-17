import pdf_check as pc


def _minimal_pdf(pages: int, w: int = 595, h: int = 842) -> bytes:
    objs = ["<< /Type /Catalog /Pages 2 0 R >>",
            "<< /Type /Pages /Kids [" + " ".join(f"{3 + i} 0 R" for i in range(pages)) + f"] /Count {pages} >>"]
    objs += [f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {w} {h}] >>" for _ in range(pages)]
    body = "%PDF-1.4\n" + "".join(f"{i + 1} 0 obj\n{o}\nendobj\n" for i, o in enumerate(objs))
    return (body + "trailer\n<< /Root 1 0 R >>\n%%EOF\n").encode("latin-1")


def test_stdlib_scan_counts_pages_and_size(tmp_path):
    p = tmp_path / "a.pdf"
    p.write_bytes(_minimal_pdf(3))
    res = pc.via_stdlib(p)
    assert res["pages"] == 3 and res["size_pt"] == (595.0, 842.0)


def test_evaluate_limits():
    res = {"pages": 12, "size_pt": (612.0, 792.0), "fonts": [], "approximate": False}
    probs = pc.evaluate(res, 10, "A4", False)
    assert any("limit 10" in p for p in probs) and any("not A4" in p for p in probs)
    assert pc.evaluate(res, 12, "Letter", False) == []


def test_not_a_pdf_exits_2(tmp_path):
    p = tmp_path / "x.pdf"
    p.write_text("hello", encoding="utf-8")
    assert pc.main([str(p)]) == 2


def test_unreadable_size_or_pages_reported():
    res = {"pages": 0, "size_pt": None, "fonts": [], "approximate": True}
    probs = pc.evaluate(res, 10, "A4", False)
    assert len(probs) == 2
