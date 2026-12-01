"""Deterministic rules: check the evidence and set the RAG colour. No AI is used here.

The LLM only proposes a date or an offset with a quote. This module checks that the
quote exists word for word in the cited document, that the document is grid operator
correspondence, and that the date or number of days is really in the quote. Only then
does it calculate the buffer to the deadline and set the colour ("no evidence, no
colour"). If any check fails, the result is NO_EVIDENCE.

The check always runs on the original-language quote (German for grid operators). The
English translation is shown to readers but is never used to set the colour.

These rules cannot tell whether a newer e-mail has replaced the cited one, or whether the
date in the quote is the commissioning date and not, for example, a site visit. They also
rely on the document type being correct. The project manager must check these points.
"""
import re
from datetime import date, timedelta

TRUSTED_SOURCE_TYPES = {"grid operator correspondence"}

MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August",
             "September", "October", "November", "December"]
MONTHS_DE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
             "September", "Oktober", "November", "Dezember"]


def norm(text):
    return re.sub(r"\s+", " ", text).strip() if isinstance(text, str) else ""


def quote_in_text(quote, text):
    """True if the quote appears word for word. It must not start or end inside a word or
    number, so "4. Oktober 2027" is not found in "14. Oktober 2027"."""
    quote = norm(quote)
    pattern = rf"(?<!\w)(?<!\d[.,]){re.escape(quote)}(?!\w)"
    return bool(quote) and re.search(pattern, norm(text)) is not None


def colour(buffer_days, red_below=30, amber_below=90):
    if buffer_days is None:
        return "NO_EVIDENCE"
    if buffer_days < red_below:
        return "RED"
    return "AMBER" if buffer_days < amber_below else "GREEN"


def date_patterns(day):
    """The three supported date formats. Any other format gives NO_EVIDENCE."""
    return [
        rf"{day.day} {MONTHS_EN[day.month - 1]} {day.year}",    # 4 October 2027
        rf"{day.day}\. {MONTHS_DE[day.month - 1]} {day.year}",  # 4. Oktober 2027
        rf"{day.day:02d}\.{day.month:02d}\.{day.year}",         # 04.10.2027
    ]


def date_in_text(day, text):
    """True if the date appears in the text in one of the supported formats."""
    return any(re.search(rf"(^|\D){p}(\D|$)", text) for p in date_patterns(day))


def days_in_text(days, text):
    """True if the text says "N days", "N Tage" or "N Tagen" and N is the whole number."""
    pattern = rf"(?<![\w\-])(?<!\d[.,]){days} (days|Tage|Tagen)\b"
    return re.search(pattern, text) is not None


def add_days(day, days):
    """Add days to a date. Returns None if the result is not a valid calendar date."""
    try:
        return day + timedelta(days=days)
    except OverflowError:
        return None


def check_evidence(project, documents, evidence, red_below=30, amber_below=90):
    """Return the status record for one project.

    project: dict with deadline and planned_commissioning_date (ISO dates)
    documents: the documents the LLM saw (after PII redaction), each with source_id,
        type and text
    evidence: dict with evidence_type, commissioning_date, offset_days, source_id, quote,
        quote_en and rationale
    """
    expected, problem = None, None
    evidence = evidence or {}
    kind = evidence.get("evidence_type")
    if kind not in ("explicit_date", "offset_from_baseline", "none"):
        problem = "Unknown evidence type"
    elif kind == "none":
        problem = "No commissioning date in the evidence"
    else:
        doc = next((d for d in documents if d["source_id"] == evidence.get("source_id")), None)
        quote = norm(evidence.get("quote"))
        if not doc:
            problem = "Cited source does not exist"
        elif doc.get("type") not in TRUSTED_SOURCE_TYPES:
            problem = f"Cited source is a {doc.get('type')}, not grid operator correspondence"
        elif not quote_in_text(quote, doc["text"]):
            problem = "Quote not found in the cited source"
        elif kind == "explicit_date":
            try:
                day = date.fromisoformat(evidence.get("commissioning_date") or "")
            except (TypeError, ValueError):
                day = None
            if day and date_in_text(day, quote):
                expected = day
            else:
                problem = "Date not found in the quote"
        else:
            days = evidence.get("offset_days")
            # type() instead of isinstance(), because True also counts as an int.
            if type(days) is not int or days <= 0 or not days_in_text(days, quote):
                problem = "Number of days not found in the quote"
            else:
                expected = add_days(
                    date.fromisoformat(project["planned_commissioning_date"]), days)
                if expected is None:
                    problem = "Number of days is too large"
    buffer = (date.fromisoformat(project["deadline"]) - expected).days if expected else None
    return {
        "evidence_status": colour(buffer, red_below, amber_below),
        "buffer_days": buffer,
        "expected_date": expected.isoformat() if expected else None,
        "source_id": None if problem else evidence.get("source_id"),
        "quote": None if problem else evidence.get("quote"),
        # The translation helps the reader; it is AI output and is NOT checked by code.
        "quote_en": None if problem else evidence.get("quote_en"),
        "rationale": evidence.get("rationale") if not problem else problem,
        "check_passed": problem is None,
        "check_message": problem or "Quote and date verified in the cited source",
    }
