"""Read a new grid operator letter that a project manager pastes or uploads.

The letter is used for one run only. It is never written to the data files, and the
workflow does not save its original text (see ReviewWorkflow.check_letter). The text is
untrusted: it goes through the same redaction, retrieval, extraction and rules as every
other document, and the app shows it as plain text. Any instructions in it are just text.

Supported: pasted text, .txt, .eml (the plain text part) and PDF files with a text layer.
A scanned PDF has no text layer and is refused with a plain message.
"""
import io
import re
import unicodedata
from datetime import date
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser

from mvp.rules import TRUSTED_SOURCE_TYPES

GRID = "grid operator correspondence"
assert GRID in TRUSTED_SOURCE_TYPES

MAX_CHARS = 20_000
MAX_BYTES = 2_000_000  # about 2 MB for an uploaded file
MAX_PDF_PAGES = 20
LANGUAGES = ("de", "en")
FILE_TYPES = ("txt", "eml", "pdf")
UPLOAD_PREFIX = "UPLOAD-"

NO_TEXT_LAYER = ("This PDF is a scan or has no text layer, so it cannot be read. Paste the "
                 "text instead.")


class LetterError(ValueError):
    """The letter cannot be used. The message is safe to show to users."""


def is_upload(run_id):
    """True for a run that used an uploaded letter."""
    return f":{UPLOAD_PREFIX}" in (run_id or "")


def clean_text(text):
    """Unify line breaks and remove control characters, except line breaks and tabs."""
    text = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))
    text = "".join(c for c in text if c in "\n\t" or unicodedata.category(c)[0] != "C")
    return re.sub(r"\n{3,}", "\n\n", text).strip()


class _TextOnly(HTMLParser):
    """Keeps the text of an HTML e-mail and drops all tags, scripts and styles."""

    def __init__(self):
        super().__init__()
        self.parts, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag in ("br", "p", "div", "tr", "li"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def html_to_text(html):
    parser = _TextOnly()
    parser.feed(html)
    return "".join(parser.parts)


def read_txt(data):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def read_eml(data):
    """Return (text, date of the e-mail or None). Attachments are ignored."""
    message = BytesParser(policy=policy.default).parsebytes(data)
    body = message.get_body(preferencelist=("plain", "html"))
    if body is None:
        raise LetterError("The e-mail has no text part. Paste the text instead")
    try:
        text = body.get_content()
    except (LookupError, ValueError):
        raise LetterError("The e-mail text could not be read. Paste the text instead") from None
    if body.get_content_type() == "text/html":
        text = html_to_text(text)
    subject = str(message.get("subject") or "").strip()
    if subject:
        text = f"{subject}\n\n{text}"
    try:
        sent = parsedate_to_datetime(str(message["date"])).date() if message["date"] else None
    except (TypeError, ValueError):
        sent = None
    return text, sent


def read_pdf(data):
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise LetterError("The PDF is protected by a password. Paste the text instead")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise LetterError(f"The PDF has more than {MAX_PDF_PAGES} pages. Upload only the "
                              "letter")
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except LetterError:
        raise
    except (PyPdfError, ValueError, KeyError, TypeError, OSError):
        raise LetterError("The PDF could not be read. Paste the text instead") from None
    if not text.strip():
        raise LetterError(NO_TEXT_LAYER.rstrip("."))
    return text


def read_upload(name, data):
    """Return (text, date found in the file or None) for an uploaded file."""
    if len(data) > MAX_BYTES:
        raise LetterError(f"The file is larger than {MAX_BYTES // 1_000_000} MB. Upload a smaller "
                          "file or paste the text")
    kind = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if kind == "txt":
        return read_txt(data), None
    if kind == "eml":
        return read_eml(data)
    if kind == "pdf":
        return read_pdf(data), None
    raise LetterError("Upload a .txt, .eml or .pdf file")


def make_letter(text, letter_date, language, organisation, now):
    """Check the letter and return it as one more grid operator document.

    now is a timezone-aware datetime. It sets the source ID, and the letter date must not
    be later than its day.
    """
    text = clean_text(text or "")
    if not text:
        raise LetterError("The letter is empty. Paste the text or upload a file")
    if len(text) > MAX_CHARS:
        raise LetterError(f"The letter has {len(text):,} characters. The limit is "
                          f"{MAX_CHARS:,}. Paste only the letter")
    if language not in LANGUAGES:
        raise LetterError("Choose German or English as the language")
    if not isinstance(letter_date, date):
        raise LetterError("Enter the letter date")
    if letter_date > now.date():
        raise LetterError("The letter date is in the future. Enter the date shown on the letter")
    stamp = now.strftime("%Y%m%dT%H%M%S") + f"{now.microsecond // 1000:03d}Z"
    return {"source_id": f"{UPLOAD_PREFIX}{stamp}", "date": letter_date.isoformat(),
            "type": GRID, "language": language,
            "organisation": clean_text(organisation or "")[:200], "text": text}
