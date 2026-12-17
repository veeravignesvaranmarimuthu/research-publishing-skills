import datetime as dt
import json

import pytest

import select_guidelines as sg
from conftest import SKILL_DIR

CATALOG = SKILL_DIR / "references" / "reporting_guidelines.json"
TODAY = dt.date(2026, 12, 17)


@pytest.fixture(scope="module")
def catalog():
    return sg.load_catalog(CATALOG)


def test_catalog_entries_are_well_formed(catalog):
    ids = [g["id"] for g in catalog["guidelines"]]
    assert len(ids) == len(set(ids))
    for g in catalog["guidelines"]:
        assert g["url"].startswith("https://")
        assert set(g["study_types"]) <= set(catalog["study_types"]), g["id"]
        if g["verified_on"]:
            dt.date.fromisoformat(g["verified_on"])


def test_trial_returns_base_guideline_without_ai_extension(catalog):
    ids = [r["id"] for r in sg.select(catalog, ["randomized_trial"], [], TODAY)]
    assert ids == ["CONSORT-2025"]


def test_ai_feature_adds_extension(catalog):
    ids = {r["id"] for r in sg.select(catalog, ["randomized_trial"], ["ai"], TODAY)}
    assert ids == {"CONSORT-2025", "CONSORT-AI-2020"}


def test_unverified_entry_is_marked_verify(catalog):
    rows = sg.select(catalog, ["scoping_review"], [], TODAY)
    assert rows[0]["status"].startswith("verify")


def test_stale_entry_is_marked_verify(catalog):
    rows = sg.select(catalog, ["observational"], [], dt.date(2028, 1, 1))
    assert rows[0]["status"].startswith("verify (")


def test_unknown_design_raises(catalog):
    with pytest.raises(ValueError):
        sg.select(catalog, ["not_a_design"], [], TODAY)


def test_cli_no_match_exits_2(tmp_path):
    cat = {"study_types": {"x": "x"}, "guidelines": []}
    p = tmp_path / "c.json"
    p.write_text(json.dumps(cat), encoding="utf-8")
    assert sg.main(["--catalog", str(p), "--design", "x"]) == 2


def test_cli_json_output(capsys):
    assert sg.main(["--design", "systematic_review", "--json", "--today", "2026-12-17"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows[0]["id"] == "PRISMA-2020"
