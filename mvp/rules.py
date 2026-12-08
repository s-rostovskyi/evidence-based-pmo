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

The date check also reads the full sentence of the cited e-mail around the quote, so a
quote cut from a longer sentence cannot hide its context. The result is NO_EVIDENCE if that
sentence gives another date besides the claimed one and the planned date, or says that
the date is cancelled, cannot be kept or is not confirmed (German and English word lists
below). For a number of days, only the "not confirmed" words apply: "100 Tage gegenüber
dem vereinbarten 27.08.2027" names the old date on purpose. Words that introduce a new
date, such as "verschoben auf", "verschiebt sich", "neuer Termin" or "new date", are not
treated as cancellation.

The check also reads the one sentence directly after the quote, for a date and for a
number of days. A cancel or not-confirmed word there ("Dieser Termin ist vorläufig.") gives
NO_EVIDENCE, but only if that sentence has no date of its own, does not point back to an
earlier date ("der bisherige Termin entfällt") and names no other event ("Der Termin für
die Inspektion ist vorläufig."). A not-confirmed date that is already after the deadline
stays NO_EVIDENCE with an urgent reason (PROVISIONAL_LATE); there is no extra status.

The rules match words and do not understand meaning. They can still accept the wrong date
if a sentence cancels or questions a date in words that are not in the lists, if the date
that no longer applies is in another sentence that the rules link to the new date, or if
a number of days is for something else, such as paperwork. Besides the quoted sentence
they read only the next one: a qualifier two sentences away, or in words that are not in
the lists, is still missed (test cases: mvp/tests/data/neighbour_sentence_synthetic.json).
They can miss a newer e-mail that uses none of the listed words. They also rely on the
type and date of each document being correct. The project manager must check these points,
even when the status is GREEN.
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


# A sentence with these words says that its date no longer applies.
CANCELLED = re.compile(
    r"\bentf(ä|ae)llt\b|\bentfallen\b|\babgesagt\b|\bstorniert\b|\bhinf(ä|ae)llig\b"
    r"|\bnicht mehr\b|\bnicht (ein)?gehalten\b|\bnicht einhalten\b"
    r"|\bcancell?ed\b|\bno longer\b|\b(cannot|can ?not|can't|will not|won't) be (kept|met)\b",
    re.IGNORECASE)
# A sentence with these words says that its date or number of days is not confirmed.
NOT_CONFIRMED = re.compile(
    r"\b(noch )?nicht bestätigt\b|\bunbestätigt\w*|\bvorläufig\w*|\bunter (dem )?Vorbehalt\b"
    r"|\bnot (yet )?confirmed\b|\bunconfirmed\b|\btentative(ly)?\b|\bprovisional(ly)?\b"
    r"|\bsubject to\b",
    re.IGNORECASE)
# Any date in a supported format, to find a second date in a sentence.
ANY_DATE = re.compile(
    rf"(?<!\d)(\d{{1,2}}) ({'|'.join(MONTHS_EN)}) (\d{{4}})(?!\d)"
    rf"|(?<!\d)(\d{{1,2}})\. ({'|'.join(MONTHS_DE)}) (\d{{4}})(?!\d)"
    r"|(?<![\d.])(\d{2})\.(\d{2})\.(\d{4})(?!\d)")
SENTENCE_END = re.compile(r"(?<=[.!?;])(?<!\b\d\.)(?<!\b\d\d\.)\s+")
# The sentence after the quote is about the claimed date only if it does not point back
# to an earlier date ("der bisherige Termin entfällt") ...
EARLIER_DATE = re.compile(
    r"\bbisherig\w*|\balte[nrs]?\b|\bursprünglich\w*|\bvorherig\w*"
    r"|\bprevious\b|\boriginal\b|\bearlier\b|\bold\b",
    re.IGNORECASE)
# ... and names no other event ("Der Termin für die Inspektion ist vorläufig").
OTHER_EVENT = re.compile(
    r"\bInspektion\w*|\bBegehung\w*|\bAbnahme\w*|\bBesichtigung\w*|\bPrüfung\w*"
    r"|\binspections?\b|\bsite visits?\b|\bacceptance tests?\b",
    re.IGNORECASE)

TWO_DATES = "The sentence gives more than one date, so check which one applies"
DATE_CANCELLED = ("The sentence says this date is cancelled or cannot be kept, so check which "
                  "date applies")
NOT_CONFIRMED_YET = ("The sentence says this date is not confirmed, so check with the grid "
                     "operator")
NEXT_CANCELLED = ("The next sentence says this date no longer applies, so check which date "
                  "applies")
NEXT_NOT_CONFIRMED = ("The next sentence says this date is not confirmed, so check with the "
                      "grid operator")
# A not-confirmed date that is already after the deadline: still NO_EVIDENCE (no new
# status), but the reason tells the project manager to act now.
PROVISIONAL_LATE = ("The grid operator gives a provisional date that is already after the "
                    "deadline, so check with the grid operator now")


def norm(text):
    return re.sub(r"\s+", " ", text).strip() if isinstance(text, str) else ""


def find_quote(quote, text):
    """The match of the quote in the normalised text, or None. The quote must not start or
    end inside a word or number, so "4. Oktober 2027" is not found in "14. Oktober 2027"."""
    quote = norm(quote)
    pattern = rf"(?<!\w)(?<!\d[.,]){re.escape(quote)}(?!\w)"
    return re.search(pattern, norm(text)) if quote else None


def quote_in_text(quote, text):
    """True if the quote appears word for word (see find_quote)."""
    return find_quote(quote, text) is not None


def sentence_spans(text):
    """(start, end) of each sentence of the normalised text."""
    spans, start = [], 0
    for end in [m.start() for m in SENTENCE_END.finditer(text)] + [len(text)]:
        spans.append((start, end))
        start = end + 1
    return spans


def quote_context(quote, text):
    """The full sentences of the text that the quote touches, so a quote cut from a longer
    sentence is checked with the rest of that sentence."""
    text, found = norm(text), find_quote(quote, text)
    if not found:
        return ""
    return " ".join(text[start:end] for start, end in sentence_spans(text)
                    if start < found.end() and end > found.start())


def next_sentence(quote, text):
    """The one sentence that directly follows the last sentence the quote touches, or ""."""
    text, found = norm(text), find_quote(quote, text)
    if not found:
        return ""
    return next((text[start:end] for start, end in sentence_spans(text)
                 if start >= found.end()), "")


def next_sentence_problem(sentence):
    """The reason if the sentence after the quote cancels or questions the claimed date,
    else None. It counts only if it has no date of its own, does not point back to an
    earlier date and names no other event; so "Der bisherige Termin entfällt." and
    "Ihr Termin am 2. Juni 2027 kann leider nicht gehalten werden." keep the new date."""
    if (not sentence or dates_in_text(sentence) or EARLIER_DATE.search(sentence)
            or OTHER_EVENT.search(sentence)):
        return None
    if CANCELLED.search(sentence):
        return NEXT_CANCELLED
    if NOT_CONFIRMED.search(sentence):
        return NEXT_NOT_CONFIRMED
    return None


def late_if_provisional(problem, expected, deadline):
    """A not-confirmed date after the deadline gets the urgent reason (still NO_EVIDENCE)."""
    if (problem in (NOT_CONFIRMED_YET, NEXT_NOT_CONFIRMED) and expected and deadline
            and expected > deadline):
        return PROVISIONAL_LATE
    return problem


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
    return [s for s in SENTENCE_END.split(norm(text)) if COMMISSIONING.search(s)]


def dates_in_text(text):
    """All dates in a supported format. Invalid dates such as 31.02.2027 are skipped."""
    found = set()
    for m in ANY_DATE.finditer(text):
        if m.group(1):
            day, month, year = m.group(1), MONTHS_EN.index(m.group(2)) + 1, m.group(3)
        elif m.group(4):
            day, month, year = m.group(4), MONTHS_DE.index(m.group(5)) + 1, m.group(6)
        else:
            day, month, year = m.group(7), m.group(8), m.group(9)
        try:
            found.add(date(int(year), int(month), int(day)))
        except ValueError:
            continue
    return found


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


def check_explicit_date(claimed, planned, quote, context="", following="", deadline=None):
    """Return (expected date, problem). One of them is always None. context is the full
    sentence of the source around the quote (see quote_context), following the sentence
    after it (see next_sentence), deadline the project deadline (for PROVISIONAL_LATE)."""
    day = parse_date(claimed)
    if day is None or not date_in_text(day, quote):
        return None, "Date not found in the quote"
    sentences = [s for s in commissioning_sentences(quote) if date_in_text(day, s)]
    if not sentences:
        return None, "The quote does not link the date to commissioning or grid connection"
    # "60 Tage nach dem Termin am 1. Juni 2027": 1 June is the starting point, not the answer.
    if day == planned and any(re.search(r"\d (days|Tage|Tagen)\b", s) for s in sentences):
        return None, "The quote counts days from the planned date, so it is not the new date"
    full = [s for s in commissioning_sentences(context or quote) if date_in_text(day, s)]
    # The planned date may stand next to the new one: "am 1. Juni 2027 verschiebt sich auf
    # den 4. Oktober 2027". Any other second date gives NO_EVIDENCE.
    if any(dates_in_text(s) - {day, planned} for s in full):
        return None, TWO_DATES
    if any(CANCELLED.search(s) for s in full):
        return None, DATE_CANCELLED
    if any(NOT_CONFIRMED.search(s) for s in full):
        return None, late_if_provisional(NOT_CONFIRMED_YET, day, deadline)
    if problem := next_sentence_problem(following):
        return None, late_if_provisional(problem, day, deadline)
    return day, None


def check_offset(days, planned, quote, context="", following="", deadline=None):
    """Return (expected date, problem). One of them is always None. Another date in the
    sentence is allowed here: "100 Tage gegenüber dem vereinbarten 27.08.2027". following
    and deadline as in check_explicit_date."""
    # type() instead of isinstance(), because True also counts as an int.
    if type(days) is not int or days <= 0 or not days_in_text(days, quote):
        return None, "Number of days not found in the quote"
    if not any(days_in_text(days, s) for s in commissioning_sentences(quote)):
        return None, ("The quote does not link the number of days to commissioning or grid "
                      "connection")
    expected = add_days(planned, days)
    if any(days_in_text(days, s) and NOT_CONFIRMED.search(s)
           for s in commissioning_sentences(context or quote)):
        return None, late_if_provisional(NOT_CONFIRMED_YET, expected, deadline)
    if not expected:
        return None, "Number of days is too large"
    if problem := next_sentence_problem(following):
        return None, late_if_provisional(problem, expected, deadline)
    return expected, None


def provisional_basis(doc, evidence, context, following, expected, deadline):
    """What the reviewer needs for a PROVISIONAL_LATE result: the letter, the date sentence,
    the sentence that says the date is not confirmed, and how late the date is. For the
    reviewer only: it is never evidence, sets no colour and is not in the decision log.
    Dates are ISO strings, so the checkpoint can save them."""
    same_sentence = any(NOT_CONFIRMED.search(s) for s in commissioning_sentences(context))
    return {
        "source_id": doc["source_id"],
        "source_date": doc.get("date"),
        "quote": evidence.get("quote"),
        "quote_en": evidence.get("quote_en"),
        "qualifier": context if same_sentence else following,
        "provisional_date": expected.isoformat(),
        "deadline": deadline.isoformat(),
        "days_after_deadline": (expected - deadline).days,
    }


def check_evidence(project, documents, evidence, red_below=30, amber_below=90):
    """Return the status record for one project.

    project: dict with deadline and planned_commissioning_date (ISO dates)
    documents: ALL documents of the project after PII redaction, not only the ones that
        retrieval found. Otherwise a newer e-mail could be missed. Each one needs
        source_id, type, date (ISO) and text.
    evidence: dict with evidence_type, commissioning_date, offset_days, source_id, quote,
        quote_en and rationale
    """
    expected, problem, provisional = None, None, None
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
                       "connection, so check which e-mail applies")
        else:
            planned = date.fromisoformat(project["planned_commissioning_date"])
            deadline = date.fromisoformat(project["deadline"])
            context = quote_context(quote, doc["text"])
            following = next_sentence(quote, doc["text"])
            if kind == "explicit_date":
                expected, problem = check_explicit_date(
                    evidence.get("commissioning_date"), planned, quote, context, following,
                    deadline)
            else:
                expected, problem = check_offset(evidence.get("offset_days"), planned, quote,
                                                 context, following, deadline)
            if problem == PROVISIONAL_LATE:
                # The date the grid operator gave, though not confirmed. Only for the
                # reviewer's basis below; expected stays None, so no colour is set.
                late = (parse_date(evidence.get("commissioning_date"))
                        if kind == "explicit_date"
                        else add_days(planned, evidence.get("offset_days")))
                provisional = provisional_basis(doc, evidence, context, following, late,
                                                deadline)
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
        # Reviewer-only basis of a provisional date after the deadline; never evidence.
        "provisional": provisional,
    }
