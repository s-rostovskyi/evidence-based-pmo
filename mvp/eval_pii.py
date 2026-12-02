"""Check personal data redaction on all 30 synthetic v2 projects.

Run from the repository root: python -m mvp.eval_pii

Counts the documents that still contain a known name, e-mail address or phone number after
redaction, in three settings: the NER first pass alone, NER with the second pass over the
project, and both with the deny-list (as in the app). Checks per language that no date was
removed, and lists the values that were redacted as PERSON but are not names. The result is
saved as mvp/results/pii_check_synthetic.json. No LLM is called.

Known values come from the synthetic generator: the author fields are the names, and the
e-mail addresses and phone numbers are taken from the original texts.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mvp.config import ROOT, settings  # noqa: E402
from mvp.pii import DATE_RE, directory_from_authors, redact_documents  # noqa: E402

RESULT_FILE = ROOT / "mvp/results/pii_check_synthetic.json"
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE_RE = re.compile(r"\+\d[\d ]{8,}\d")


def known_values(cases):
    names = set(directory_from_authors(cases))
    texts = [d["text"] for case in cases for d in case["documents"]]
    return {"name": names,
            "email": {m for text in texts for m in EMAIL_RE.findall(text)},
            "phone": {m for text in texts for m in PHONE_RE.findall(text)}}


def name_parts(names):
    return {part for name in names for part in name.split()}


def leaks(text, known):
    """The kinds of known values that are still in the text."""
    return sorted(kind for kind, values in known.items()
                  if any(re.search(rf"(?<!\w){re.escape(v)}(?!\w)", text) for v in values))


def run(cases, directory=(), second_pass=True):
    """Redact every project. Returns the counts for one setting."""
    known = known_values(cases)
    parts = name_parts(known["name"])
    leaked, dates_removed = [], Counter()
    not_names, dropped = Counter(), Counter()
    for case in cases:
        redacted, p = redact_documents(case, case["documents"], directory, second_pass)
        for original, after in zip(case["documents"], redacted):
            kinds = leaks(after["text"], known)
            if kinds:
                leaked.append({"language": original["language"],
                               "text": f"{original['source_id']} ({original['language']}): "
                                       + ", ".join(kinds)})
            # Every date string must still be there, as often as before.
            lost = Counter(DATE_RE.findall(original["text"])) - Counter(
                DATE_RE.findall(after["text"]))
            dates_removed[original["language"]] += sum(lost.values())
        for language, entity, value in p.found:
            if entity == "PERSON" and not set(value.split()) <= parts:
                not_names[(language, value)] += 1
        for item in p.dropped:
            dropped[item] += 1
    by_language = Counter(item["language"] for item in leaked)
    return {
        "documents_with_leak": len(leaked),
        "by_language": {lang: by_language.get(lang, 0) for lang in ("en", "de")},
        "leaked_documents": sorted(item["text"] for item in leaked),
        "dates_removed": {lang: dates_removed.get(lang, 0) for lang in ("en", "de")},
        "non_names_redacted_as_person": {
            lang: [f"{value} (x{count})" for (language, value), count in sorted(not_names.items())
                   if language == lang] for lang in ("en", "de")},
        # Spans that a recognizer found but the safety net kept, because they hold a date
        # or are longer than a name.
        "dropped_by_safety_net": {
            lang: [f"{entity}: {value} (x{count})"
                   for (language, entity, value), count in sorted(dropped.items())
                   if language == lang] for lang in ("en", "de")},
    }


def compact_json(value, indent=0):
    """JSON with one line per short object or list, so the file is easy to read."""
    line = json.dumps(value, ensure_ascii=False)
    if not isinstance(value, (dict, list)) or len(line) + indent <= 90:
        return line
    pad = " " * (indent + 2)
    if isinstance(value, list):
        items = [pad + compact_json(item, indent + 2) for item in value]
        return "[\n" + ",\n".join(items) + "\n" + " " * indent + "]"
    items = [f"{pad}{json.dumps(key)}: {compact_json(item, indent + 2)}"
             for key, item in value.items()]
    return "{\n" + ",\n".join(items) + "\n" + " " * indent + "}"


def main():
    cases = json.loads(settings().data_file.read_text(encoding="utf-8"))
    documents = [d for case in cases for d in case["documents"]]
    languages = Counter(d["language"] for d in documents)
    known = known_values(cases)
    result = {
        "data_label": "synthetic",
        "data_file": settings().data_file.relative_to(ROOT).as_posix(),
        "projects": len(cases), "documents": len(documents),
        "documents_by_language": {lang: languages[lang] for lang in ("en", "de")},
        "known_values": {kind: len(values) for kind, values in known.items()},
        "deny_list": "all author names in the synthetic data (production: contacts directory)",
        "leak_definition": "a redacted document still contains a known full name, e-mail "
                           "address or phone number",
        "settings": {
            "ner_first_pass_only": "NER per document, no second pass, no deny-list",
            "ner_only": "NER plus the second pass over the project, no deny-list",
            "with_deny_list": "NER, the second pass and the deny-list (used by the app)"},
        "ner_first_pass_only": run(cases, second_pass=False),
        "ner_only": run(cases),
        "with_deny_list": run(cases, directory=directory_from_authors(cases)),
    }
    RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
    RESULT_FILE.write_text(compact_json(result) + "\n", encoding="utf-8", newline="\n")
    for setting in result["settings"]:
        r = result[setting]
        print(f"{setting}: {r['documents_with_leak']} of {len(documents)} documents leak "
              f"(en {r['by_language']['en']}, de {r['by_language']['de']}); dates removed "
              f"{r['dates_removed']}")
    print(f"Saved {RESULT_FILE.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
