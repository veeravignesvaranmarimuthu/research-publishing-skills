from decimal import Decimal

import numbers_check as nc


def test_rounding_agreement():
    assert nc.agree(Decimal("41.27"), Decimal("41.3"))
    assert not nc.agree(Decimal("41.3"), Decimal("42"))


def test_parse_value_handles_separators_and_n_equals():
    assert nc.parse_value("n = 1,204") == Decimal("1204")
    assert nc.parse_value("\u22120.5") == Decimal("-0.5")
    assert nc.parse_value("12 to 15") is None


def test_mismatch_found_for_same_quantity_only():
    items = [
        {"quantity": "Sample size", "value": "412", "unit": "participants", "location": "Abstract"},
        {"quantity": "sample size (N)", "value": "421", "unit": "participants", "location": "Table 1"},
        {"quantity": "response rate", "value": "41.27%", "unit": "", "location": "3.1"},
        {"quantity": "response rate", "value": "41.3%", "unit": "", "location": "Abstract"},
    ]
    mism, unparsed = nc.find_mismatches(items)
    assert len(mism) == 1 and mism[0]["quantity"] == "sample size"
    assert unparsed == []


def test_bad_item_raises():
    import pytest
    with pytest.raises(ValueError):
        nc.find_mismatches([{"value": "1"}])
