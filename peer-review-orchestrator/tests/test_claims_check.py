import json

import claims_check as cc

MAP = "# Map\n## 3. Claims\nC1 causal L0010\nC2 novelty L0020\n## 4. Numbers\nC9 is not a claim here\n"


def _row(**kw):
    base = {"claim_id": "C1", "claim_type": "causal", "location": "2.1", "evidence_refs": "Table 2",
            "strength": "Strong", "finding_id": ""}
    return {**base, **kw}


def test_map_ids_come_from_claims_section():
    assert cc.map_claim_ids(MAP) == {"C1", "C2"}


def test_valid_matrix_passes():
    rows = [_row(), _row(claim_id="C02", claim_type="novelty", strength="Weak", evidence_refs="", finding_id="R4-01")]
    errs, summary = cc.check({"C1", "C2"}, rows, {"R4-01"})
    assert errs == []
    assert summary["by_type"] == {"causal": 1, "novelty": 1}


def test_missing_claim_and_unknown_finding_reported():
    rows = [_row(strength="Unsupported", finding_id="R4-99")]
    errs, _ = cc.check({"C1", "C2"}, rows, {"R4-01"})
    assert any("R4-99" in e for e in errs)
    assert any("C2 from map.md has no row" in e for e in errs)


def test_strong_needs_evidence_and_types_are_checked():
    errs, _ = cc.check({"C1"}, [_row(evidence_refs="", claim_type="vibes")], set())
    assert any("evidence_refs" in e for e in errs)
    assert any("claim_type" in e for e in errs)


def test_cli(tmp_path):
    (tmp_path / "map.md").write_text(MAP, encoding="utf-8")
    led = tmp_path / "ledger"
    led.mkdir()
    (led / "R4.jsonl").write_text(json.dumps({"id": "R4-01"}) + "\n", encoding="utf-8")
    (led / "R4_claims.csv").write_text(
        "claim_id,claim_type,location,evidence_refs,strength,finding_id\n"
        "C1,causal,2.1,Table 2,Strong,\nC2,novelty,1,,Weak,R4-01\n", encoding="utf-8")
    rc = cc.main(["--map", str(tmp_path / "map.md"), "--claims", str(led / "R4_claims.csv"), "--ledger-dir", str(led)])
    assert rc == 0
