"""The only place where the LLM is called. It extracts evidence and never sets a colour.

Each model request goes through these steps:
1. The budget check stops new requests once the daily budget has been used.
2. The circuit breaker pauses requests to a model after three failures in a row.
3. Temporary errors are retried with exponential backoff and jitter.
4. If a fallback model is set, it is used when the primary model fails.

If nothing works, the result is evidence_type "none" with the rationale "LLM unavailable",
so the rules return NO_EVIDENCE. Error messages are never logged, because they can contain
document text or part of a key.

The offline backend uses regular expressions instead of an LLM. It is only for tests and
for running the UI without a key. The UI must show OFFLINE_BANNER when it is used.
"""
import json
import logging
import random
import re
import threading
import time
from dataclasses import dataclass
from datetime import date, datetime, timezone
from functools import lru_cache
from typing import Literal

import openai
from langchain.chat_models import init_chat_model
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel, ConfigDict

from mvp.config import ROOT, settings
from mvp.rules import (MONTHS_DE, MONTHS_EN, TRUSTED_SOURCE_TYPES, commissioning_sentences,
                       parse_date)

log = logging.getLogger(__name__)

UNAVAILABLE = "LLM unavailable"
OFFLINE_BANNER = ("OFFLINE TEST MODE: no AI model is used. Results come from simple text "
                  "patterns and must not be used for decisions.")

# USD per 1 million tokens (input, output). Cached input tokens are counted at the full
# input price, so the tracked cost can be higher than the real cost. gpt-6-luna also
# charges USD 0.125 per 1M cache-write tokens, which is not tracked; with prompts this short
# that is a small amount. OpenAI will shut down gpt-5-mini on 2026-12-11 and gpt-4o-mini on
# 2027-01-14 (do not use either for new work):
# https://developers.openai.com/api/docs/deprecations (checked 2026-12-02)
# https://developers.openai.com/api/docs/models/gpt-4o-mini (checked 2026-12-02)
# https://developers.openai.com/api/docs/models/gpt-5.4-mini (checked 2026-12-02)
# https://developers.openai.com/api/docs/models/gpt-6-luna (checked 2026-12-02)
PRICES = {
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-5-mini": (0.25, 2.00),
    "gpt-5.4-mini": (0.75, 4.50),
    "gpt-6-luna": (0.10, 0.50),
}

# The prompt and the first six fields come from Round 1, so both versions stay in step.
ROUND_1 = json.loads((ROOT / "langsmith/extraction_config.json").read_text(encoding="utf-8"))
SYSTEM_PROMPT = ROUND_1["system_prompt"] + (
    " If several grid operator messages give different dates, use the latest message. Copy "
    "the quote word for word in its original language, usually German. Put an English "
    "translation of the quote in quote_en. Write the rationale in English. Each document has "
    "a date. If grid operator messages give different dates, use the message with the latest "
    "date field, even if the wording is the same. A message that says it replaces an earlier "
    "one always overrides it.")
# Only these document fields are sent. Names in "author" and the reference answers are not.
DOCUMENT_FIELDS = ("source_id", "date", "type", "language", "text")


class CommissioningEvidence(BaseModel):
    """What the LLM returns. Every field is required, but some can be null."""
    model_config = ConfigDict(extra="forbid")

    evidence_type: Literal["explicit_date", "offset_from_baseline", "none"]
    commissioning_date: str | None
    offset_days: int | None
    source_id: str | None
    quote: str | None
    quote_en: str | None
    rationale: str


@dataclass(frozen=True)
class Extraction:
    """The evidence and how it was produced. Tokens and cost are for the answer used."""
    evidence: CommissioningEvidence
    backend: Literal["live", "offline", "unavailable"]
    model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0


def no_evidence(rationale):
    return CommissioningEvidence(
        evidence_type="none", commissioning_date=None, offset_days=None, source_id=None,
        quote=None, quote_en=None, rationale=rationale)


# --- 1. Retry ---

class InvalidAnswer(Exception):
    """The model answered, but not in the required format."""


# The provider is working, but this answer cannot be used.
ANSWER_ERRORS = (InvalidAnswer, openai.LengthFinishReasonError,
                 openai.ContentFilterFinishReasonError)


def is_temporary(error):
    """True for timeouts, connection errors, rate limits and 5xx errors."""
    if getattr(error, "code", None) == "insufficient_quota":
        return False  # A 429 error that waiting cannot fix.
    status = getattr(error, "status_code", None)
    if isinstance(status, int):
        return status in (408, 429) or status >= 500
    return isinstance(error, (TimeoutError, openai.APIConnectionError))


def backoff_seconds(attempt, cap=8.0, rand=random.random):
    """Wait time after failed attempt 1, 2, ...: 1 s, 2 s, 4 s and so on, up to the cap.
    Jitter picks a random value between half of that time and the full time."""
    delay = min(cap, 2.0 ** (attempt - 1))
    return delay * (0.5 + 0.5 * rand())


def call_with_retry(call, max_attempts=3, sleep=time.sleep):
    for attempt in range(1, max_attempts + 1):
        try:
            return call()
        except Exception as error:
            if attempt == max_attempts or not is_temporary(error):
                raise
            sleep(backoff_seconds(attempt))


# --- 2. Circuit breaker ---

class CircuitOpen(Exception):
    """The model is paused after repeated failures."""


class CircuitBreaker:
    """closed: requests are allowed. open: requests are blocked during the cool-down.
    half-open: one trial request decides whether to close or open the circuit again."""

    def __init__(self, max_failures=3, cooldown_s=60.0, clock=time.monotonic):
        self.max_failures, self.cooldown_s, self.clock = max_failures, cooldown_s, clock
        self.state, self.failures, self.opened_at = "closed", 0, 0.0
        self._lock = threading.Lock()

    def before_call(self):
        with self._lock:
            if self.state == "open" and self.clock() - self.opened_at >= self.cooldown_s:
                self.state = "half-open"  # This request is the trial.
            elif self.state != "closed":
                raise CircuitOpen

    def is_blocking(self):
        """True if a request now would be refused. This does not change the state."""
        with self._lock:
            return self.state == "half-open" or (
                self.state == "open" and self.clock() - self.opened_at < self.cooldown_s)

    def success(self):
        with self._lock:
            self.state, self.failures = "closed", 0

    def failure(self):
        with self._lock:
            self.failures += 1
            if self.state == "half-open" or self.failures >= self.max_failures:
                self.state, self.opened_at = "open", self.clock()


# --- 3. Tokens, cost and budget ---

class BudgetExceeded(Exception):
    """The daily budget has been used, or the cost cannot be tracked."""


def base_model_name(model):
    """"openai:gpt-4o-mini-2024-07-18" -> "gpt-4o-mini"."""
    return re.sub(r"-\d{4}-\d{2}-\d{2}$", "", model.split(":", 1)[-1])


def cost_usd(model, input_tokens, output_tokens):
    input_price, output_price = PRICES[base_model_name(model)]
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000


class UsageTracker:
    """Adds up tokens and cost for the current UTC day.

    Totals are kept in memory, so they start again at zero after a restart. The cost is only
    known after a response, so the last request can go over the budget, as can requests that
    run at the same time. Failed requests without usage data are not counted.
    """

    def __init__(self, budget_usd, today=lambda: datetime.now(timezone.utc).date()):
        self.budget_usd, self.today = budget_usd, today
        self._lock = threading.Lock()
        self._reset()

    def _reset(self):
        self.day = self.today()
        self.responses = self.input_tokens = self.output_tokens = 0
        self.cost_usd, self.usage_missing = 0.0, False

    def _new_day(self):
        if self.today() != self.day:
            self._reset()

    def check(self):
        with self._lock:
            self._new_day()
            # "not <" also stops requests if the budget is not a number (NaN).
            if self.usage_missing or not self.cost_usd < self.budget_usd:
                raise BudgetExceeded

    def record(self, model, usage):
        """Record one response. Returns (input tokens, output tokens, cost)."""
        with self._lock:
            self._new_day()
            self.responses += 1
            if not usage:
                self.usage_missing = True  # The cost is unknown, so stop further requests.
                return 0, 0, 0.0
            tokens_in, tokens_out = usage["input_tokens"], usage["output_tokens"]
            cost = cost_usd(model, tokens_in, tokens_out)
            self.input_tokens += tokens_in
            self.output_tokens += tokens_out
            self.cost_usd += cost
            return tokens_in, tokens_out, cost


# --- 4. Models ---

class ModelClient:
    """One model with its own circuit breaker. The usage tracker is shared."""

    def __init__(self, name, chat_model, tracker, sleep=time.sleep, clock=time.monotonic):
        self.name, self.tracker, self.sleep = name, tracker, sleep
        self.breaker = CircuitBreaker(clock=clock)
        # include_raw keeps the original response, which contains the token usage.
        self.chain = chat_model.with_structured_output(CommissioningEvidence, include_raw=True)

    def _request(self, messages):
        self.tracker.check()  # before every attempt, including retries
        response = self.chain.invoke(messages)
        usage = getattr(response["raw"], "usage_metadata", None)
        # Record first, because an answer in the wrong format also costs money.
        tokens_in, tokens_out, cost = self.tracker.record(self.name, usage)
        if response["parsed"] is None:
            raise InvalidAnswer
        return Extraction(response["parsed"], "live", self.name, tokens_in, tokens_out, cost)

    def call(self, messages):
        self.tracker.check()
        self.breaker.before_call()
        try:
            result = call_with_retry(lambda: self._request(messages), sleep=self.sleep)
        except BaseException as error:
            # These errors are about one project or the budget, not about the provider.
            if (isinstance(error, ANSWER_ERRORS + (BudgetExceeded,))
                    or getattr(error, "status_code", None) in (400, 413, 422)):
                self.breaker.success()
            else:
                self.breaker.failure()
            log.warning("LLM request failed: model=%s error=%s status=%s", self.name,
                        type(error).__name__, getattr(error, "status_code", None))
            raise
        self.breaker.success()
        return result


def model_options(temperature, timeout_s, reasoning_effort=None):
    """Options for init_chat_model. max_retries=0 because call_with_retry does the retries.
    A temperature of None is not sent, because some models reject this parameter. A
    reasoning effort is sent only if set: gpt-6-luna rejects temperature 0 but accepts
    reasoning_effort "none" (checked with one call on 2026-12-02)."""
    options = {"timeout": timeout_s, "max_retries": 0}
    if temperature is not None:
        options["temperature"] = temperature
    if reasoning_effort:
        options["reasoning_effort"] = reasoning_effort
    return options


def document_order(document):
    """Oldest first, with grid operator e-mails after all other documents, so the newest
    grid operator e-mail is always last."""
    return (document.get("type") in TRUSTED_SOURCE_TYPES, str(document.get("date") or ""),
            str(document.get("source_id") or ""))


def build_messages(project, documents):
    content = {"planned_commissioning_date": project["planned_commissioning_date"],
               "documents": [{k: d[k] for k in DOCUMENT_FIELDS if k in d}
                             for d in sorted(documents, key=document_order)]}
    return [("system", SYSTEM_PROMPT), ("human", json.dumps(content, ensure_ascii=False))]


class EvidenceExtractor:
    """Keep one instance per process, so the circuit breakers and budget keep their state."""

    def __init__(self, config, make_model=init_chat_model, sleep=time.sleep,
                 clock=time.monotonic):
        if config.llm_backend not in ("live", "offline"):
            raise ValueError("PMO_LLM_BACKEND must be 'live' or 'offline'")
        self.offline = config.llm_backend == "offline"
        self.tracker = UsageTracker(config.daily_budget_usd)
        self.clients, self.chain = [], None
        if self.offline:
            return
        # The reasoning effort applies to the primary model only, because older models
        # such as gpt-4o-mini reject the parameter.
        models = [(config.primary_model, config.temperature, config.reasoning_effort)]
        if config.fallback_model:
            models.append((config.fallback_model, config.fallback_temperature, None))
        for name, _, _ in models:
            if base_model_name(name) not in PRICES:
                raise ValueError(f"Add a price for {name} to PRICES in mvp/llm.py, "
                                 "so the budget can be checked")
        for name, temperature, effort in models:
            try:
                model = make_model(name, **model_options(temperature, config.llm_timeout_s,
                                                         effort))
                self.clients.append(ModelClient(name, model, self.tracker, sleep, clock))
            except Exception as error:  # for example, a missing key
                log.warning("LLM setup failed: model=%s error=%s", name, type(error).__name__)
        if self.clients:
            first, *others = [RunnableLambda(client.call) for client in self.clients]
            self.chain = first.with_fallbacks(others) if others else first

    def circuit_open(self):
        """True if every model is paused by its circuit breaker, so a request would not
        reach any model. Always False in offline mode."""
        return (not self.offline and bool(self.clients)
                and all(client.breaker.is_blocking() for client in self.clients))

    def extract(self, project, documents):
        if self.offline:
            return Extraction(extract_offline(project, documents), "offline")
        try:
            if self.chain is None:
                raise RuntimeError("No model is set up")
            return self.chain.invoke(build_messages(project, documents))
        except Exception as error:
            log.warning("%s: error=%s", UNAVAILABLE, type(error).__name__)
            return Extraction(no_evidence(UNAVAILABLE), "unavailable")


@lru_cache(maxsize=1)
def get_extractor():
    return EvidenceExtractor(settings())


# --- Offline backend: tests and UI without a key only ---

DATES = re.compile(
    rf"(?<!\w)(?:(\d{{1,2}})\.? ({'|'.join(MONTHS_EN + MONTHS_DE)}) (\d{{4}})"
    r"|(\d{2})\.(\d{2})\.(\d{4}))(?!\w)")


def find_dates(text):
    """Valid dates in the text, in the formats that the rules support."""
    found = []
    for day, name, year, day_2, month_2, year_2 in DATES.findall(text):
        if name:
            months = MONTHS_EN if name in MONTHS_EN else MONTHS_DE
            parts = int(year), months.index(name) + 1, int(day)
        else:
            parts = int(year_2), int(month_2), int(day_2)
        try:
            found.append(date(*parts))
        except ValueError:
            pass  # for example, 31 February
    return found


def extract_offline(project, documents):
    """Use text patterns on the latest grid operator e-mail that mentions commissioning."""
    emails = [(parse_date(d.get("date")) or date.min, d) for d in documents
              if d.get("type") in TRUSTED_SOURCE_TYPES and commissioning_sentences(d["text"])]
    if not emails:
        return no_evidence("Offline test mode: no grid operator e-mail about commissioning")
    doc = max(emails, key=lambda item: item[0])[1]
    planned = parse_date(project["planned_commissioning_date"])
    for sentence in commissioning_sentences(doc["text"]):
        result = {"source_id": doc["source_id"], "quote": sentence, "quote_en": None,
                  "rationale": "Offline test mode: found with a text pattern, not by AI"}
        dates = find_dates(sentence)
        new_dates = [d for d in dates if d != planned]
        days = re.search(r"(?<!\w)(\d+) (?:days|Tage|Tagen)\b", sentence)
        if days and not new_dates:
            return CommissioningEvidence(evidence_type="offset_from_baseline",
                                         commissioning_date=None,
                                         offset_days=int(days.group(1)), **result)
        if dates:
            return CommissioningEvidence(evidence_type="explicit_date",
                                         commissioning_date=(new_dates or dates)[-1].isoformat(),
                                         offset_days=None, **result)
    return no_evidence("Offline test mode: no commissioning date in the latest e-mail")
