"""Deterministic rules: check the evidence and set the RAG colour. No AI is used here.

The LLM only proposes a date or an offset with a quote. This module checks that the
quote exists word for word in the cited document, that the document is grid operator
correspondence, and that the date or number of days is in a quoted sentence that mentions
commissioning or grid connection. It also checks that no other grid operator e-mail from
the same day or later mentions either topic. Only then does it calculate the buffer to
the deadline and set the colour ("no evidence, no colour"). If any check fails, the
result is NO_EVIDENCE and the project manager needs to look at the project.

The check always runs on the original-language quote (German for grid operators). The
English translation is shown to readers but is never used to set the colour.

The rules match words and do not understand meaning. They can still accept the wrong date
if one sentence contains several dates, says that a date no longer applies, or gives a
number of days for something else, such as paperwork. They can miss a newer e-mail that
uses none of the listed words. They also rely on the type and date of each document being
correct. The project manager must check these points, even when the status is GREEN.
"""
import re
from datetime import date, timedelta

TRUSTED_SOURCE_TYPES = {"grid operator correspondence"}

MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August",
             "September", "October", "November", "December"]
MONTHS_DE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
             "September", "Oktober", "November", "Dezember"]

# Words for commissioning and grid connection. Only the listed endings are allowed, so
# "Netzanschlussantrag" (application) and "Inbetriebnahmeprotokoll" (report) do not match.
# "Im Anschluss" means "afterwards", so it does not match either.
COMMISSIONING = re.compile(
    r"\bInbetrieb(nahme|setzung)(s?(termin|datum|zeitpunkt|fenster))?(e?s|e?n|e)?\b"
    r"|(?<!\bim )\b(Netz)?anschluss(termin|datum|zeitpunkt|fenster)?(e?s|e?n|e)?\b"
    r"|\bin Betrieb\b|\bans Netz\b"
    r"|\bcommission(ed|ing)\b|\bgrid connection\b|\bconnected to the grid\b"
    r"|\benergi[sz](ed|ation)\b",
    re.IGNORECASE)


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


def commissioning_sentences(text):
    """The sentences that mention commissioning or grid connection. Text is not split after
    a one- or two-digit number, so "4. Oktober 2027" stays in one piece."""
    sentences = re.split(r"(?<=[.!?;])(?<!\b\d\.)(?<!\b\d\d\.)\s+", norm(text))
    return [s for s in sentences if COMMISSIONING.search(s)]


def parse_date(value):
    """Read an ISO date. Returns None if the value is missing or invalid."""
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def newer_email(cited, documents):
    """Return the ID of another grid operator e-mail that mentions commissioning or grid
    connection and may be newer than the cited one. This includes e-mails from the same day
    and e-mails without a valid date, because their order is unknown."""
    cited_day = parse_date(cited.get("date"))
    for doc in documents:
        if (doc["source_id"] == cited["source_id"] or doc.get("type") not in TRUSTED_SOURCE_TYPES
                or not commissioning_sentences(doc["text"])):
            continue
        day = parse_date(doc.get("date"))
        if day is None or day >= cited_day:
            return doc["source_id"]
    return None


def add_days(day, days):
    """Add days to a date. Returns None if the result is not a valid calendar date."""
    try:
        return day + timedelta(days=days)
    except OverflowError:
        return None


def check_explicit_date(claimed, planned, quote):
    """Return (expected date, problem). One of them is always None."""
    day = parse_date(claimed)
    if day is None or not date_in_text(day, quote):
        return None, "Date not found in the quote"
    sentences = [s for s in commissioning_sentences(quote) if date_in_text(day, s)]
    if not sentences:
        return None, "The quote does not link the date to commissioning or grid connection"
    # "60 Tage nach dem Termin am 1. Juni 2027": 1 June is the starting point, not the answer.
    if day == planned and any(re.search(r"\d (days|Tage|Tagen)\b", s) for s in sentences):
        return None, "The quote counts days from the planned date, so it is not the new date"
    return day, None


def check_offset(days, planned, quote):
    """Return (expected date, problem). One of them is always None."""
    # type() instead of isinstance(), because True also counts as an int.
    if type(days) is not int or days <= 0 or not days_in_text(days, quote):
        return None, "Number of days not found in the quote"
    if not any(days_in_text(days, s) for s in commissioning_sentences(quote)):
        return None, ("The quote does not link the number of days to commissioning or grid "
                      "connection")
    expected = add_days(planned, days)
    return expected, None if expected else "Number of days is too large"


def check_evidence(project, documents, evidence, red_below=30, amber_below=90):
    """Return the status record for one project.

    project: dict with deadline and planned_commissioning_date (ISO dates)
    documents: ALL documents of the project after PII redaction, not only the ones that
        retrieval found. Otherwise a newer e-mail could be missed. Each one needs
        source_id, type, date (ISO) and text.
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
        elif parse_date(doc.get("date")) is None:
            problem = "Cited source has no valid date"
        elif newer := newer_email(doc, documents):
            problem = (f"{newer} may be newer and also mentions commissioning or grid "
                       "connection. Check which e-mail applies")
        else:
            planned = date.fromisoformat(project["planned_commissioning_date"])
            if kind == "explicit_date":
                expected, problem = check_explicit_date(
                    evidence.get("commissioning_date"), planned, quote)
            else:
                expected, problem = check_offset(evidence.get("offset_days"), planned, quote)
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
