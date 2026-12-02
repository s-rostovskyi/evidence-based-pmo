"""Pseudonymise personal data with Microsoft Presidio before any text reaches the LLM.

Names, e-mail addresses, phone numbers and IBANs are replaced by stable placeholders such
as <PERSON_1>. The same value gets the same placeholder in all documents of a project, so
the LLM can still tell who wrote what. The rules check quotes against the redacted text.

The mapping from placeholder to original stays in memory and is never saved. It is used
only to show the original text to the project manager. The same input always gives the
same placeholders, so the app can build the mapping again when a reviewer opens a draft.

Dates and organisation names are kept on purpose: the status depends on the dates, and the
organisations here are companies and authorities, not people.
"""
import logging
import re
from functools import lru_cache

# tldextract (used by the e-mail recognizer) falls back to its bundled suffix list offline.
logging.getLogger("tldextract").setLevel(logging.CRITICAL)

ENTITIES = ["PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "IBAN_CODE"]
# One spaCy model per language. An English model on German text marks whole German
# phrases as names and removes dates, so each document goes to the model of its language.
SPACY_MODELS = {"en": "en_core_web_md", "de": "de_core_news_md"}
SCORE_THRESHOLD = 0.4
# A name is at most four words. Longer PERSON spans are whole clauses, not names.
MAX_NAME_WORDS = 4
# Dates are never personal data here, and the status depends on them:
# 04.10.2027, 4. Oktober 2027, 4 October 2027, 2027-10-04.
DATE_RE = re.compile(r"\b\d{1,2}\.\d{1,2}\.\d{4}\b|\b\d{1,2}\.? [A-ZÄÖÜ][a-zäöü]+ \d{4}\b"
                     r"|\b\d{4}-\d{2}-\d{2}\b")
PLACEHOLDER_RE = re.compile(r"<(?:PERSON|EMAIL_ADDRESS|PHONE_NUMBER|IBAN_CODE)_\d+>")


@lru_cache(maxsize=1)
def _analyzer():
    """Load Presidio and both spaCy models once. This takes several seconds."""
    from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    from presidio_analyzer.predefined_recognizers import (
        EmailRecognizer, IbanRecognizer, PhoneRecognizer, SpacyRecognizer)

    provider = NlpEngineProvider(nlp_configuration={
        "nlp_engine_name": "spacy",
        "models": [{"lang_code": k, "model_name": v} for k, v in SPACY_MODELS.items()]})
    registry = RecognizerRegistry(supported_languages=list(SPACY_MODELS))
    for language in SPACY_MODELS:
        registry.add_recognizer(SpacyRecognizer(supported_language=language,
                                                supported_entities=["PERSON"]))
        registry.add_recognizer(EmailRecognizer(supported_language=language))
        registry.add_recognizer(IbanRecognizer(supported_language=language))
        registry.add_recognizer(PhoneRecognizer(supported_language=language,
                                                supported_regions=("DE", "GB", "US")))
    return AnalyzerEngine(nlp_engine=provider.create_engine(), registry=registry,
                          supported_languages=list(SPACY_MODELS))


def date_spans(text):
    return [(m.start(), m.end()) for m in DATE_RE.finditer(text)]


def _overlaps(start, end, spans):
    return any(start < span_end and span_start < end for span_start, span_end in spans)


def _whole_word(value):
    """Match value only as a whole word, so "Ida" is not found inside "Idaho"."""
    return re.compile(rf"(?<!\w){re.escape(value)}(?!\w)")


class Pseudonymiser:
    """Keeps one placeholder per distinct value, across all documents of a project."""

    def __init__(self, keep_terms=(), directory=()):
        self.mapping = {}  # placeholder -> original
        self._reverse = {}  # original -> placeholder
        self._counts = {}
        self.keep_terms = [term for term in keep_terms if term]
        self.directory = sorted({name for name in directory if name}, key=len, reverse=True)
        # (language, entity, value) for the evaluation. Never saved.
        self.found = []  # replaced in the first pass
        self.dropped = []  # removed by the safety net

    def _placeholder(self, entity, value):
        if value not in self._reverse:
            self._counts[entity] = self._counts.get(entity, 0) + 1
            tag = f"<{entity}_{self._counts[entity]}>"
            self._reverse[value] = tag
            self.mapping[tag] = value
        return self._reverse[value]

    def _is_kept(self, value):
        return any(value in term or term in value for term in self.keep_terms)

    def detect(self, text, language="en"):
        """Return the spans to replace as (start, end, entity), without overlaps."""
        from presidio_analyzer import RecognizerResult

        language = language if language in SPACY_MODELS else "en"
        found = _analyzer().analyze(text=text, language=language, entities=ENTITIES,
                                    score_threshold=SCORE_THRESHOLD)
        results = []
        for r in found:
            # An entity never spans a line break, for example a name and the team below it.
            cut = text.find("\n", r.start, r.end)
            end = cut if cut != -1 else r.end
            value = text[r.start:end]
            # Safety net: never redact a date or a whole clause.
            if DATE_RE.search(value) or (r.entity_type == "PERSON"
                                         and len(value.split()) > MAX_NAME_WORDS):
                self.dropped.append((language, r.entity_type, value))
                continue
            results.append(RecognizerResult(r.entity_type, r.start, end, r.score))
        # Names from the contacts directory are caught even when the NER model misses them.
        for name in self.directory:
            for match in _whole_word(name).finditer(text):
                results.append(RecognizerResult("PERSON", match.start(), match.end(), 1.0))
        chosen = []
        for r in sorted(results, key=lambda r: (-r.score, r.start)):
            if not text[r.start:r.end].strip() or self._is_kept(text[r.start:r.end]):
                continue  # project and organisation names stay
            if all(r.end <= c.start or r.start >= c.end for c in chosen):
                chosen.append(r)
                self.found.append((language, r.entity_type, text[r.start:r.end]))
        return [(r.start, r.end, r.entity_type) for r in sorted(chosen, key=lambda r: r.start)]

    def redact(self, text, language="en"):
        out = text
        for start, end, entity in reversed(self.detect(text, language)):
            out = out[:start] + self._placeholder(entity, text[start:end]) + out[end:]
        return out

    def propagate(self, text):
        """Replace every value already found anywhere in the project, longest first.

        spaCy misses some names in some sentences. If a name was found once, this second
        pass removes it everywhere else too. Dates are never touched.
        """
        for value in sorted(self._reverse, key=len, reverse=True):
            protected = date_spans(text)
            text = _whole_word(value).sub(
                lambda m: (m.group() if _overlaps(m.start(), m.end(), protected)
                           else self._reverse[value]), text)
        return text

    def restore(self, text):
        """Put the original values back. Only for showing text to the reviewer."""
        return PLACEHOLDER_RE.sub(lambda m: self.mapping.get(m.group(), m.group()),
                                  text or "")

    def summary(self):
        counts = {}
        for tag in self.mapping:
            entity = tag[1:].rsplit("_", 1)[0]
            counts[entity] = counts.get(entity, 0) + 1
        return counts


def directory_from_authors(cases):
    """The demo deny-list: all author names in the synthetic data. In production this comes
    from the company's contacts directory."""
    return sorted({d["author"] for case in cases for d in case["documents"] if d.get("author")})


def redact_documents(project, documents, directory=(), second_pass=True):
    """Return (redacted documents, pseudonymiser). The author field is dropped.

    directory: known names of staff and external contacts. Without it, only the NER model
    and the second pass find names. second_pass=False is only for the evaluation.
    """
    keep = [project.get("project_name", "")] + [d.get("organisation") or "" for d in documents]
    p = Pseudonymiser(keep_terms=keep, directory=directory)
    first_pass = [p.redact(d["text"], d.get("language", "en")) for d in documents]
    redacted = [{"source_id": d["source_id"], "date": d["date"], "type": d["type"],
                 "language": d.get("language", "en"), "organisation": d.get("organisation"),
                 "text": p.propagate(text) if second_pass else text}
                for d, text in zip(documents, first_pass)]
    return redacted, p
