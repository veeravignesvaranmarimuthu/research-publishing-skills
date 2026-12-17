import copy
import json

import declarations_check as dc
from conftest import SKILL_DIR

GOOD = {
    "authors": [
        {"name": "A. Author", "orcid": "0000-0002-1825-0097", "corresponding": True, "email": "a@x.org",
         "credit_roles": ["Conceptualization", "Writing \u2013 original draft"]},
        {"name": "B. Author", "orcid": "", "corresponding": False, "credit_roles": ["Formal analysis"]},
    ],
    "statements": {"ethics": "Approved by X, ref 1.", "consent": "Written consent.", "funding": "Grant 1.",
                   "competing_interests": "The authors declare no competing interests.",
                   "data_availability": "Zenodo DOI."},
    "ai_use": {"used": True, "tools": ["Claude"], "purposes": ["editing"], "sections": ["all"],
               "responsibility_statement": "The authors reviewed all output and take full responsibility."},
}


def test_good_file_passes():
    errs, warns = dc.check(GOOD)
    assert errs == [] and warns == []


def test_orcid_checksum():
    assert dc.orcid_ok("0000-0002-1825-0097")
    assert dc.orcid_ok("https://orcid.org/0000-0001-5109-3700")
    assert not dc.orcid_ok("0000-0002-1825-0098")


def test_ai_author_and_bad_role_and_two_corresponding():
    doc = copy.deepcopy(GOOD)
    doc["authors"][1].update(name="ChatGPT", corresponding=True, credit_roles=["Typing"])
    errs, _ = dc.check(doc)
    assert any("AI tools cannot be authors" in e for e in errs)
    assert any("not a CRediT role" in e for e in errs)
    assert any("2 corresponding" in e for e in errs)


def test_ai_used_needs_responsibility_and_statement_needs_reason():
    doc = copy.deepcopy(GOOD)
    doc["ai_use"]["responsibility_statement"] = ""
    doc["statements"]["consent"] = "N/A"
    errs, warns = dc.check(doc)
    assert any("responsibility" in e for e in errs)
    assert any("consent" in w for w in warns)


def test_template_is_valid_json_with_14_roles():
    tpl = json.loads((SKILL_DIR / "assets" / "declarations_template.json").read_text(encoding="utf-8"))
    assert len(tpl["credit_roles"]) == 14
    assert {dc.role_key(r) for r in tpl["credit_roles"]} == set(dc.ROLE_KEYS)


def test_person_named_claude_is_only_a_warning():
    doc = copy.deepcopy(GOOD)
    doc["authors"][1]["name"] = "Claude Bernard"
    errs, warns = dc.check(doc)
    assert errs == [] and any("Claude Bernard" in w for w in warns)


def test_wrong_types_exit_cleanly(tmp_path):
    p = tmp_path / "d.json"
    p.write_text(json.dumps({"authors": ["just a string"], "ai_use": {"used": 1}}), encoding="utf-8")
    assert dc.main([str(p)]) == 1
    assert dc.check_ai({"used": 1}) == ["ai_use.used must be true or false"]
