import pytest

import score_totals as st


def test_rubrics_sum_to_100():
    for name, w in st.RUBRICS.items():
        assert sum(w.values()) == 100, name


def test_proposal_rubric_selected_and_scored():
    scores = {"rubric": "r2-proposal", "as_it_stands": {k: {"score": 4} for k in st.PROPOSAL_WEIGHTS}}
    res = st.compute(scores, [], mode="triage")
    assert res["totals"]["as_it_stands"] == 80.0


def test_unknown_rubric_rejected():
    with pytest.raises(ValueError):
        st.compute({"rubric": "r9", "as_it_stands": {}}, [], mode="triage")


def test_sensitivity_brackets_base():
    col = {"Novelty": 2, "Methodological rigour": 5, "Technical validity": 3}
    s = st.sensitivity(col, st.WEIGHTS, 20)
    assert s["min"] <= s["base"] <= s["max"]
    assert s["min"] < s["max"]


def test_equal_scores_have_no_sensitivity():
    col = {k: 3 for k in ("Novelty", "Results", "Discussion")}
    s = st.sensitivity(col, st.WEIGHTS, 20)
    assert s["min"] == s["max"] == s["base"] == 60.0


def test_default_rubric_unchanged():
    assert st.total({"Novelty": 5}) == 100.0


def test_sensitivity_bounds_enforced():
    with pytest.raises(ValueError):
        st.sensitivity({"Novelty": 3}, st.WEIGHTS, 100)


def test_canon_short_names_and_bad_names():
    assert st.canon("Statistics") == "Statistical / analytical rigour"
    assert st.canon("Objectives") == "Objectives / research questions"
    with pytest.raises(ValueError):
        st.canon("123")


def test_duplicate_criterion_rejected():
    with pytest.raises(ValueError):
        st.total({"Novelty": 3, "novelty ": 4})
