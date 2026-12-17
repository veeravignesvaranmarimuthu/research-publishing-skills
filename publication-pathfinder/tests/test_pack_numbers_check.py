import pack_numbers_check as pn

MS = {10: "We enrolled 1,204 adults; response rate 41.27%.", 11: "Mean age was 52.4 years.", 12: "HR 0.73 (0.61-0.88)."}


def test_numbers_found_with_rounding_and_separators():
    assert pn.check_text("We enrolled 1204 adults (41.3% responded); mean age 52 years.", MS) == []


def test_unsupported_number_flagged():
    probs = pn.check_text("Risk fell by 35%.", MS)
    assert [p["number"] for p in probs] == ["35"]


def test_anchor_is_checked_strictly():
    assert pn.check_text("Hazard ratio 0.73 [src: L0012].", MS) == []
    probs = pn.check_text("Hazard ratio 0.73 [src: L0011].", MS)
    assert probs and probs[0]["why"].startswith("not on the anchored")


def test_small_counts_and_years_ignored():
    assert pn.check_text("Three aims; 2 cohorts in 2024.", MS, ignore_years=True) == []


def test_cli(tmp_path):
    ms = tmp_path / "ms.txt"
    ms.write_text("\n".join(f"L{k:04d}| {v}" for k, v in MS.items()), encoding="utf-8")
    txt = tmp_path / "framing.md"
    txt.write_text("We enrolled 1204 adults.", encoding="utf-8")
    assert pn.main(["--ms", str(ms), "--text", str(txt)]) == 0
    txt.write_text("We enrolled 999 adults.", encoding="utf-8")
    assert pn.main(["--ms", str(ms), "--text", str(txt)]) == 1


def test_numbers_with_glued_units_are_checked():
    probs = pn.check_text("Dose 40mg for 3h.", MS)
    assert {p["number"] for p in probs} == {"40", "3"}


def test_percent_judged_at_its_own_position():
    probs = pn.check_text("Of 8 patients, 8% improved.", MS)
    assert [p["number"] for p in probs] == ["8"]
