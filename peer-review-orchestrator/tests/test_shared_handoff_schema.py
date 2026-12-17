import handoff

BASE = {
    "contract_version": "1.1",
    "caller": {"skill": "publication-pathfinder", "version": "3.1", "stage": "4"},
    "mode": "standard", "budget": "normal",
    "manuscript": {"file": "ms.docx", "sha256": "0" * 64, "supplementary": []},
    "part_a": {"TARGET_VENUE": "unknown", "FIELD": "x", "DOCUMENT_TYPE": "journal article"},
}


def _errs(part_a_extra):
    doc = {**BASE, "part_a": {**BASE["part_a"], **part_a_extra}}
    return handoff.validate(doc, handoff.find_schema("handoff_in.schema.json"))


def test_new_optional_fields_accepted():
    errs = _errs({"PERMISSION": "own work", "AI_POLICY_CHECKED": True, "RETENTION": "keep"})
    assert not [e for e in errs if "PERMISSION" in e or "RETENTION" in e or "AI_POLICY" in e]


def test_new_fields_may_be_absent_or_null():
    errs = _errs({"PERMISSION": None, "AI_POLICY_CHECKED": None, "RETENTION": None})
    assert not [e for e in errs if "PERMISSION" in e or "RETENTION" in e or "AI_POLICY" in e]


def test_bad_permission_rejected():
    assert any("PERMISSION" in e for e in _errs({"PERMISSION": "found it online"}))


def test_major_version_2_rejected(tmp_path):
    import json
    p = tmp_path / "h.json"
    p.write_text(json.dumps({**BASE, "contract_version": "2.0"}), encoding="utf-8")
    _, errs = handoff.check_file(p, "handoff_in.schema.json", "in")
    assert any("major version" in e for e in errs)
