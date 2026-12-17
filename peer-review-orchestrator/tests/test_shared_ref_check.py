import ref_check


def test_datacite_record_parses_title_and_year():
    payload = {"data": {"attributes": {"doi": "10.5281/zenodo.1", "titles": [{"title": "A dataset"}],
                                       "publicationYear": 2024, "types": {"resourceTypeGeneral": "Dataset"}}}}
    assert ref_check.datacite_record(payload) == {"title": "A dataset", "year": 2024, "type": "Dataset"}


def test_datacite_record_none_for_empty():
    assert ref_check.datacite_record(None) is None
    assert ref_check.datacite_record({"data": {}}) is None


def test_preprint_with_published_version():
    msg = {"type": "posted-content", "relation": {"is-preprint-of": [{"id": "10.1000/pub", "id-type": "doi"}]}}
    notes = ref_check.preprint_notes(msg)
    assert len(notes) == 1 and "10.1000/pub" in notes[0]


def test_preprint_without_published_version():
    assert "no published version" in ref_check.preprint_notes({"type": "posted-content"})[0]


def test_journal_article_has_no_preprint_note():
    assert ref_check.preprint_notes({"type": "journal-article"}) == []
