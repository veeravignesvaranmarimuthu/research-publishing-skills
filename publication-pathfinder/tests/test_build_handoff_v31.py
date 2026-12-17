import build_handoff as bh


def test_version_constants():
    assert bh.VERSION == "3.1" and bh.CONTRACT_VERSION == "1.1"


def test_yes_no():
    assert bh.yes_no("Yes") is True and bh.yes_no("no") is False and bh.yes_no("") is None


def test_permission_normalisation():
    assert bh.PERMISSIONS["own"] == "own work"
    assert bh.RETENTIONS["delete"] == "delete ms copies after delivery"


def test_unknown_values_warn_not_guess(capsys):
    assert bh.known({"RETENTION": "delete after delivery"}, "RETENTION", bh.RETENTIONS) == "delete ms copies after delivery"
    assert bh.known({"PERMISSION": "my supervisor said ok"}, "PERMISSION", bh.PERMISSIONS) is None
    assert "not understood" in capsys.readouterr().err
    assert bh.yes_no("yes (checked 2026-01)") is True
