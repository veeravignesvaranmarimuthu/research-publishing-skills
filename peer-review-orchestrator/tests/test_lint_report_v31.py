import lint_report as lr

HEADER = ("# Review\nReadiness: Ready after P1\nTotals: as it stands 61; excluding pending 64\n"
          "Scores are uncalibrated: compare only with runs of the same skill revision and rubric.\n"
          "Draft for the authors: check every statement before acting on it or sending it.\n\n")
MAJOR_OK = ("## 5. Major comments\nMAJ-1 Issue: x. Why it matters: y. Action: add z to 2.1. "
            "Location: 2.1 Methods, \"quote\".\n\n## 6. Moderate comments\n")


def test_clean_report_passes():
    errs, warns = lr.lint_tone(HEADER + MAJOR_OK)
    assert errs == [] and warns == []


def test_decision_as_fact_is_error():
    errs, _ = lr.lint_tone(HEADER + "## 1. Overall\nThis paper will be rejected.\n" + MAJOR_OK)
    assert any("editorial outcome" in e for e in errs)


def test_missing_accountability_line_is_error():
    errs, _ = lr.lint_tone(HEADER.replace("Draft for the authors", "Draft") + MAJOR_OK)
    assert any("Draft for the authors" in e for e in errs)


def test_major_without_action_is_error():
    bad = "## 5. Major comments\nMAJ-2 Issue: x. Why it matters: y. Location: 3.\n"
    errs, _ = lr.lint_tone(HEADER + bad)
    assert any("MAJ-2" in e and "action" in e for e in errs)
    errs2, _ = lr.lint_tone(HEADER + bad, actionability=False)
    assert not any("MAJ-2" in e for e in errs2)


def test_tone_is_warning_only():
    errs, warns = lr.lint_tone(HEADER + "## 1. Overall\nThe authors fail to justify n.\n" + MAJOR_OK)
    assert errs == [] and any("authors fail" in w for w in warns)


def test_cross_reference_to_other_major_is_not_a_new_entry():
    txt = ("## 5. Major comments\nMAJ-1 Issue: x, see MAJ-2. Why it matters: y. Action: z. Location: 2.\n"
           "MAJ-2 Issue: a. Why it matters: b. Action: c. Location: 3.\n")
    errs, _ = lr.lint_tone(HEADER + txt)
    assert errs == []


def test_non_trivial_is_not_flagged():
    _, warns = lr.lint_tone(HEADER + "## 1. Overall\nA non-trivial extension.\n" + MAJOR_OK)
    assert warns == []
