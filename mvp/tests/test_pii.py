"""Tests for personal data redaction. All names and addresses are invented.

The corpus checks use only the synthetic dev projects. mvp/eval_pii.py reports on all 30.
"""
import json
from dataclasses import replace

import pytest

from mvp.config import ROOT, Settings
from mvp.eval_pii import RESULT_FILE, known_values, run
from mvp.pii import DATE_RE, Pseudonymiser, directory_from_authors, redact_documents

GERMAN_EMAIL = ("Ihr Termin am 4. Oktober 2027 kann leider nicht gehalten werden. Die "
                "Inbetriebnahme wird auf den 04.12.2027 verschoben.\n\n"
                "Mit freundlichen Grüßen\nLena Lorenz\nExample Grid North\n"
                "lena.lorenz@grid1.example.org | +49 30 23125 899")
ENGLISH_REPORT = ("Week 40 report for Project Aster. The baseline plan shows commissioning on "
                  "4 October 2027.\n\nKind regards,\nJonas Ebert\nProject team\n"
                  "jonas.ebert@developer.example.com | +49 30 23125 123")
PROJECT = {"project_id": "SYN2-TEST", "project_name": "Project Aster"}


def document(source_id, text, language, author="Lena Lorenz", organisation="Example Grid North"):
    return {"source_id": source_id, "date": "2026-11-26",
            "type": "grid operator correspondence", "language": language, "author": author,
            "organisation": organisation, "text": text}


@pytest.fixture(scope="module")
def cases():
    return json.loads((ROOT / "data/project_documents_v2_synthetic.json")
                      .read_text(encoding="utf-8"))


# --- One document ---

def test_german_email_is_redacted_and_keeps_dates_and_organisation():
    text = Pseudonymiser(keep_terms=["Example Grid North"]).redact(GERMAN_EMAIL, "de")
    for value in ("Lena Lorenz", "lena.lorenz@grid1.example.org", "+49 30 23125 899"):
        assert value not in text
    for placeholder in ("<PERSON_1>", "<EMAIL_ADDRESS_1>", "<PHONE_NUMBER_1>"):
        assert placeholder in text
    assert "4. Oktober 2027" in text and "04.12.2027" in text
    assert "Example Grid North" in text
    assert "Mit freundlichen Grüßen" in text


def test_english_report_is_redacted_and_keeps_project_name_and_date():
    text = Pseudonymiser(keep_terms=["Project Aster"]).redact(ENGLISH_REPORT, "en")
    assert "Jonas Ebert" not in text and "jonas.ebert@" not in text
    assert "Project Aster" in text and "4 October 2027" in text


def test_a_date_that_looks_like_a_phone_number_is_kept():
    """The German phone recognizer marks 04.12.2027 as a phone number. The safety net
    drops that span."""
    p = Pseudonymiser()
    text = "Bitte senden Sie die Unterlagen bis zum 04.12.2027."
    assert p.redact(text, "de") == text
    assert all(DATE_RE.search(value) for _, _, value in p.dropped)


def test_a_person_span_longer_than_four_words_is_dropped(monkeypatch):
    from presidio_analyzer import RecognizerResult

    import mvp.pii as pii
    text = "Die Anlage wird von Herrn Max Muster und Team geprüft."
    clause = RecognizerResult("PERSON", text.index("Herrn"), text.index(" geprüft"), 0.85)

    class Analyzer:
        def analyze(self, **_):
            return [clause]
    monkeypatch.setattr(pii, "_analyzer", lambda: Analyzer())
    p = Pseudonymiser()
    assert p.redact(text, "de") == text
    assert p.dropped == [("de", "PERSON", "Herrn Max Muster und Team")]


def test_unknown_language_uses_the_english_model():
    assert "Jonas Ebert" not in Pseudonymiser().redact(ENGLISH_REPORT, "fr")


# --- Placeholders across a project ---

def test_same_value_gets_the_same_placeholder_in_every_document():
    documents = [document("A", GERMAN_EMAIL, "de"),
                 document("B", GERMAN_EMAIL.replace("4. Oktober", "5. Oktober"), "de")]
    redacted, p = redact_documents(PROJECT, documents)
    signatures = [d["text"].split("Grüßen\n", 1)[1] for d in redacted]
    assert signatures[0] == signatures[1]
    assert p.summary() == {"PERSON": 1, "EMAIL_ADDRESS": 1, "PHONE_NUMBER": 1}


def test_different_people_get_different_placeholders():
    documents = [document("A", GERMAN_EMAIL, "de"),
                 document("B", ENGLISH_REPORT, "en", "Jonas Ebert", "Project team")]
    _, p = redact_documents(PROJECT, documents)
    names = {value for tag, value in p.mapping.items() if tag.startswith("<PERSON_")}
    assert names == {"Lena Lorenz", "Jonas Ebert"}


def test_second_pass_replaces_a_name_everywhere_but_never_inside_a_date():
    p = Pseudonymiser()
    p._placeholder("PERSON", "Lena Lorenz")
    p._placeholder("PERSON", "Mai")  # a wrong PERSON value from another document
    text = "Rückfrage an Lena Lorenz zum Termin am 4. Mai 2027. Mai bleibt offen."
    assert p.propagate(text) == ("Rückfrage an <PERSON_1> zum Termin am 4. Mai 2027. "
                                 "<PERSON_2> bleibt offen.")


def test_deny_list_finds_names_that_the_model_misses_and_only_whole_words(monkeypatch):
    import mvp.pii as pii

    class FindsNothing:
        def analyze(self, **_):
            return []
    monkeypatch.setattr(pii, "_analyzer", lambda: FindsNothing())
    p = Pseudonymiser(directory=["Ida"])
    text = p.redact("ida and Idaho are kept, Ida is not.", "en")
    assert text == "ida and Idaho are kept, <PERSON_1> is not."


def test_restore_gives_back_the_original_text():
    redacted, p = redact_documents(PROJECT, [document("A", GERMAN_EMAIL, "de")])
    assert p.restore(redacted[0]["text"]) == GERMAN_EMAIL
    assert p.restore("<PERSON_9> is unknown") == "<PERSON_9> is unknown"
    assert p.restore(None) == ""


def test_author_field_is_dropped_and_other_fields_are_kept():
    redacted, _ = redact_documents(PROJECT, [document("A", GERMAN_EMAIL, "de")])
    assert set(redacted[0]) == {"source_id", "date", "type", "language", "organisation", "text"}
    assert "Lena Lorenz" not in json.dumps(redacted, ensure_ascii=False)


def test_redaction_is_repeatable():
    """The app builds the mapping again for the reviewer, so it must not change."""
    documents = [document("A", GERMAN_EMAIL, "de"),
                 document("B", ENGLISH_REPORT, "en", "Jonas Ebert", "Project team")]
    first, p1 = redact_documents(PROJECT, documents)
    second, p2 = redact_documents(PROJECT, documents)
    assert first == second and p1.mapping == p2.mapping


# --- Synthetic dev projects ---

def test_dev_projects_leak_nothing_and_lose_no_date(cases):
    dev = [case for case in cases if case["split"] == "dev"]
    for result in (run(dev), run(dev, directory=directory_from_authors(cases))):
        assert result["documents_with_leak"] == 0, result["leaked_documents"]
        assert result["dates_removed"] == {"en": 0, "de": 0}
        assert result["non_names_redacted_as_person"] == {"en": [], "de": []}


def test_known_values_cover_every_signature(cases):
    known = known_values(cases)
    for case in cases:
        for d in case["documents"]:
            assert d["author"] in known["name"]
            assert any(email in d["text"] for email in known["email"])
            assert any(phone in d["text"] for phone in known["phone"])


def test_result_file_is_small_and_shows_no_leak_with_the_deny_list():
    result = json.loads(RESULT_FILE.read_text(encoding="utf-8"))
    assert RESULT_FILE.stat().st_size < 20_000
    assert result["data_label"] == "synthetic"
    assert result["projects"] == 30 and result["documents"] == 216
    for setting in ("ner_first_pass_only", "ner_only", "with_deny_list"):
        assert result[setting]["dates_removed"] == {"en": 0, "de": 0}
    assert result["with_deny_list"]["documents_with_leak"] == 0


# --- In the workflow ---

def test_redaction_can_be_turned_off():
    from mvp.graph import redact_case
    config = replace(Settings(), redact_pii=False)
    documents = [document("A", GERMAN_EMAIL, "de")]
    assert redact_case(config, PROJECT, documents) == (documents, None)
