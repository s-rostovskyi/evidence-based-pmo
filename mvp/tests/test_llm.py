"""Unit tests for the LLM module. They use a fake chat model, and network access is blocked.

All data here is synthetic. The held-out test set is not used.
"""
import json
import logging
from datetime import date
from types import SimpleNamespace

import pytest
from langchain.chat_models import init_chat_model
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from mvp import llm
from mvp.config import Settings
from mvp.llm import (PRICES, UNAVAILABLE, BudgetExceeded, CircuitBreaker, CircuitOpen,
                     CommissioningEvidence, EvidenceExtractor, UsageTracker, backoff_seconds,
                     build_messages, cost_usd, extract_offline, is_temporary, model_options)
from mvp.rules import check_evidence

PRIMARY, FALLBACK = "openai:gpt-4o-mini", "openai:gpt-5-mini"
PROJECT = {"project_id": "P", "deadline": "2027-12-01",
           "planned_commissioning_date": "2027-06-01"}
QUOTE = "Die Inbetriebnahme ist am 4. Oktober 2027."
DOCUMENTS = [{"source_id": "P-MAIL-1", "type": "grid operator correspondence",
              "date": "2026-11-26", "language": "de", "author": "Invented Name",
              "organisation": "Example Grid", "text": QUOTE}]
EVIDENCE = CommissioningEvidence(
    evidence_type="explicit_date", commissioning_date="2027-10-04", offset_days=None,
    source_id="P-MAIL-1", quote=QUOTE, quote_en="Commissioning is on 4 October 2027.",
    rationale="The grid operator gives a date.")
USAGE = {"input_tokens": 1000, "output_tokens": 100, "total_tokens": 1100}


class ApiError(Exception):
    """Looks like a provider error with an HTTP status code."""

    def __init__(self, status_code, code=None, message="secret text"):
        super().__init__(message)
        self.status_code, self.code = status_code, code


class FakeChatModel:
    """Returns the scripted responses in order and repeats the last one."""

    def __init__(self, *script):
        self.script, self.calls, self.messages = list(script), 0, None

    def with_structured_output(self, schema, include_raw):
        assert schema is CommissioningEvidence and include_raw is True

        def respond(messages):
            self.calls, self.messages = self.calls + 1, messages
            step = self.script.pop(0) if len(self.script) > 1 else self.script[0]
            if isinstance(step, BaseException):
                raise step
            return step
        return RunnableLambda(respond)


def answer(parsed=EVIDENCE, usage=USAGE):
    return {"raw": AIMessage(content="", usage_metadata=usage), "parsed": parsed,
            "parsing_error": None if parsed else ValueError("secret text")}


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def config(**changes):
    values = dict(llm_backend="live", primary_model=PRIMARY, fallback_model="",
                  temperature=0.0, fallback_temperature=None, reasoning_effort="",
                  llm_timeout_s=60.0, daily_budget_usd=1.0)
    return SimpleNamespace(**{**values, **changes})


def extractor(primary, fallback=None, **changes):
    """Return (extractor, list of waiting times, clock)."""
    models, waits, clock = {PRIMARY: primary, FALLBACK: fallback}, [], Clock()
    if fallback:
        changes["fallback_model"] = FALLBACK
    result = EvidenceExtractor(config(**changes), make_model=lambda name, **_: models[name],
                               sleep=waits.append, clock=clock)
    return result, waits, clock


def assert_unavailable(result):
    assert result.backend == "unavailable"
    assert result.evidence.evidence_type == "none"
    assert result.evidence.rationale == UNAVAILABLE
    status = check_evidence(PROJECT, DOCUMENTS, result.evidence.model_dump())
    assert status["evidence_status"] == "NO_EVIDENCE"


# --- Schema, prompt and input ---

def test_schema_has_the_round_1_fields_plus_quote_en():
    schema = CommissioningEvidence.model_json_schema()
    round_1 = llm.ROUND_1["schema"]
    assert list(schema["properties"]) == [
        *round_1["required"][:-1], "quote_en", round_1["required"][-1]]
    assert set(schema["required"]) == set(schema["properties"])
    assert schema["additionalProperties"] is False
    assert (schema["properties"]["evidence_type"]["enum"]
            == round_1["properties"]["evidence_type"]["enum"])


def test_prompt_reuses_round_1_and_adds_the_new_instructions():
    assert llm.SYSTEM_PROMPT == llm.ROUND_1["system_prompt"] + (
        " If several grid operator messages give different dates, use the latest message. "
        "Copy the quote word for word in its original language, usually German. Put an "
        "English translation of the quote in quote_en. Write the rationale in English. "
        f"{NEW_SENTENCE}")


NEW_SENTENCE = (
    "Each document has a date. If grid operator messages give different dates, use the "
    "message with the latest date field, even if the wording is the same. A message that "
    "says it replaces an earlier one always overrides it.")


def test_documents_are_sent_oldest_first_with_grid_operator_emails_last():
    def document(source_id, kind, day):
        return {"source_id": source_id, "type": kind, "date": day, "text": source_id}
    documents = [
        document("MAIL-OLD", "grid operator correspondence", "2026-11-19"),
        document("REPORT-NEW", "weekly project report", "2026-11-23"),
        document("MAIL-NEW", "grid operator correspondence", "2026-11-26"),
        document("REPORT-OLD", "weekly project report", "2026-11-09"),
        document("EXT", "external e-mail", "2026-11-28"),
        document("NO-DATE", "meeting minutes", None)]
    sent = json.loads(build_messages(PROJECT, documents)[1][1])["documents"]
    assert [d["source_id"] for d in sent] == [
        "NO-DATE", "REPORT-OLD", "REPORT-NEW", "EXT", "MAIL-OLD", "MAIL-NEW"]
    assert [d["source_id"] for d in documents][0] == "MAIL-OLD"  # input is unchanged


def test_only_allowed_fields_are_sent():
    project = {**PROJECT, "reported_status": "GREEN", "reference": {"true_status": "RED"}}
    messages = build_messages(project, DOCUMENTS)
    content = json.loads(messages[1][1])
    assert set(content) == {"planned_commissioning_date", "documents"}
    assert set(content["documents"][0]) == {"source_id", "date", "type", "language", "text"}
    for private in ("Invented Name", "true_status", "reported_status"):
        assert private not in messages[1][1]


def test_successful_call_returns_evidence_tokens_and_cost():
    model = FakeChatModel(answer())
    result = extractor(model)[0].extract(PROJECT, DOCUMENTS)
    assert (result.evidence, result.backend, result.model) == (EVIDENCE, "live", PRIMARY)
    assert (result.input_tokens, result.output_tokens) == (1000, 100)
    assert result.cost_usd == pytest.approx(0.00021)
    assert model.messages == build_messages(PROJECT, DOCUMENTS)


# --- Model settings ---

def test_temperature_is_set_in_config_and_can_be_left_out(monkeypatch):
    monkeypatch.delenv("PMO_TEMPERATURE", raising=False)
    # The default primary model (gpt-6-luna) rejects temperature 0, so none is sent.
    monkeypatch.delenv("PMO_PRIMARY_MODEL", raising=False)
    assert Settings().temperature is None
    # Another primary model gets temperature 0 unless PMO_TEMPERATURE says otherwise.
    monkeypatch.setenv("PMO_PRIMARY_MODEL", PRIMARY)
    assert Settings().temperature == 0.0
    monkeypatch.setenv("PMO_TEMPERATURE", "")
    assert Settings().temperature == 0.0
    monkeypatch.setenv("PMO_TEMPERATURE", "none")
    assert Settings().temperature is None
    assert model_options(0.0, 60) == {"timeout": 60, "max_retries": 0, "temperature": 0.0}
    assert model_options(None, 60) == {"timeout": 60, "max_retries": 0}


def test_each_model_gets_its_own_temperature_and_no_hidden_retries():
    seen = {}

    def make_model(name, **options):
        seen[name] = options
        return FakeChatModel(answer())
    EvidenceExtractor(config(fallback_model=FALLBACK), make_model=make_model)
    assert seen[PRIMARY] == {"timeout": 60.0, "max_retries": 0, "temperature": 0.0}
    assert seen[FALLBACK] == {"timeout": 60.0, "max_retries": 0}


def test_langchain_sends_no_temperature_when_it_is_none():
    # Builds the real LangChain model, but does not call it.
    model = init_chat_model(FALLBACK, api_key="not-a-key", **model_options(None, 60))
    assert "temperature" not in model._default_params
    assert model.max_retries == 0


# --- 1. Retry ---

def test_retry_then_success():
    model = FakeChatModel(ApiError(429), ApiError(503), answer())
    client, waits, _ = extractor(model)
    result = client.extract(PROJECT, DOCUMENTS)
    assert (result.backend, model.calls) == ("live", 3)
    assert 0.5 <= waits[0] <= 1 and 1 <= waits[1] <= 2
    assert client.clients[0].breaker.state == "closed"


def test_retry_stops_after_three_attempts():
    model = FakeChatModel(TimeoutError())
    client, waits, _ = extractor(model)
    assert_unavailable(client.extract(PROJECT, DOCUMENTS))
    assert (model.calls, len(waits)) == (3, 2)


@pytest.mark.parametrize("status", [400, 401, 403, 404, 422])
def test_no_retry_on_other_4xx_errors(status):
    model = FakeChatModel(ApiError(status))
    client, waits, _ = extractor(model)
    assert_unavailable(client.extract(PROJECT, DOCUMENTS))
    assert (model.calls, waits) == (1, [])


@pytest.mark.parametrize("error, expected", [
    (TimeoutError(), True), (ApiError(408), True), (ApiError(429), True),
    (ApiError(500), True), (ApiError(503), True), (ApiError(400), False),
    (ApiError(422), False), (ApiError(429, code="insufficient_quota"), False),
    (ValueError(), False),
])
def test_which_errors_are_temporary(error, expected):
    assert is_temporary(error) is expected


def test_real_openai_errors_are_classified():
    # Uses the real error classes without sending a request.
    request = SimpleNamespace(headers={}, method="POST", url="https://example.com")
    timeout = llm.openai.APITimeoutError.__new__(llm.openai.APITimeoutError)
    timeout.request = request
    assert is_temporary(timeout) is True
    for name, status, expected in (("RateLimitError", 429, True),
                                   ("InternalServerError", 500, True),
                                   ("BadRequestError", 400, False)):
        error_class = getattr(llm.openai, name)
        error = error_class.__new__(error_class)
        error.status_code, error.code = status, None
        assert is_temporary(error) is expected, name


def test_backoff_doubles_has_jitter_and_is_capped_at_8_seconds():
    longest = [backoff_seconds(n, rand=lambda: 1.0) for n in range(1, 7)]
    shortest = [backoff_seconds(n, rand=lambda: 0.0) for n in range(1, 7)]
    assert longest == [1, 2, 4, 8, 8, 8]
    assert shortest == [0.5, 1, 2, 4, 4, 4]


# --- 2. Circuit breaker ---

def test_circuit_opens_after_three_failures_and_closes_after_a_good_trial():
    model = FakeChatModel(*[ApiError(500)] * 9, answer())
    client, _, clock = extractor(model)
    breaker = client.clients[0].breaker
    for expected in ("closed", "closed", "open"):  # each failure includes three attempts
        assert_unavailable(client.extract(PROJECT, DOCUMENTS))
        assert breaker.state == expected
    assert model.calls == 9
    clock.now = 59.9
    assert_unavailable(client.extract(PROJECT, DOCUMENTS))
    assert model.calls == 9  # blocked, so no request
    clock.now = 60.0
    assert client.extract(PROJECT, DOCUMENTS).backend == "live"
    assert (model.calls, breaker.state, breaker.failures) == (10, "closed", 0)


def test_half_open_allows_one_trial_and_a_failed_trial_opens_the_circuit_again():
    clock = Clock()
    breaker = CircuitBreaker(clock=clock)
    for _ in range(3):
        breaker.before_call()
        breaker.failure()
    clock.now = 60
    breaker.before_call()
    assert breaker.state == "half-open"
    with pytest.raises(CircuitOpen):
        breaker.before_call()  # a second request during the trial
    breaker.failure()
    assert breaker.state == "open"
    clock.now = 119
    with pytest.raises(CircuitOpen):
        breaker.before_call()


def test_a_success_resets_the_failure_count():
    breaker = CircuitBreaker()
    for result in (breaker.failure, breaker.failure, breaker.success,
                   breaker.failure, breaker.failure):
        breaker.before_call()
        result()
    assert breaker.state == "closed"


@pytest.mark.parametrize("step", [ApiError(400), ApiError(422), answer(parsed=None)])
def test_one_bad_request_or_answer_does_not_open_the_circuit(step):
    client, _, _ = extractor(FakeChatModel(step))
    for _ in range(4):
        assert_unavailable(client.extract(PROJECT, DOCUMENTS))
    assert client.clients[0].breaker.state == "closed"


def test_an_interrupted_trial_does_not_block_the_circuit_forever():
    client, _, clock = extractor(FakeChatModel(*[ApiError(401)] * 3, KeyboardInterrupt(),
                                               answer()))
    for _ in range(3):
        client.extract(PROJECT, DOCUMENTS)
    clock.now = 60
    with pytest.raises(KeyboardInterrupt):
        client.extract(PROJECT, DOCUMENTS)
    assert client.clients[0].breaker.state == "open"
    clock.now = 120
    assert client.extract(PROJECT, DOCUMENTS).backend == "live"


# --- 3. Fallback ---

@pytest.mark.parametrize("step, primary_calls", [
    (ApiError(500), 3), (ApiError(400), 1), (answer(parsed=None), 1)])
def test_fallback_is_used_when_the_primary_model_fails(step, primary_calls):
    primary, fallback = FakeChatModel(step), FakeChatModel(answer())
    result = extractor(primary, fallback)[0].extract(PROJECT, DOCUMENTS)
    assert (result.backend, result.model) == ("live", FALLBACK)
    assert (primary.calls, fallback.calls) == (primary_calls, 1)


def test_fallback_is_used_while_the_primary_circuit_is_open():
    primary, fallback = FakeChatModel(ApiError(500)), FakeChatModel(answer())
    client, _, _ = extractor(primary, fallback)
    for _ in range(5):
        assert client.extract(PROJECT, DOCUMENTS).model == FALLBACK
    assert (primary.calls, fallback.calls) == (9, 5)


def test_fallback_is_not_called_after_a_success():
    primary, fallback = FakeChatModel(answer()), FakeChatModel(answer())
    assert extractor(primary, fallback)[0].extract(PROJECT, DOCUMENTS).model == PRIMARY
    assert fallback.calls == 0


def test_no_fallback_when_the_setting_is_empty():
    client, _, _ = extractor(FakeChatModel(ApiError(500)))
    assert len(client.clients) == 1
    assert_unavailable(client.extract(PROJECT, DOCUMENTS))


def test_total_failure_gives_none():
    primary, fallback = FakeChatModel(ApiError(500)), FakeChatModel(TimeoutError())
    assert_unavailable(extractor(primary, fallback)[0].extract(PROJECT, DOCUMENTS))
    assert (primary.calls, fallback.calls) == (3, 3)


def test_setup_failure_gives_none_and_does_not_switch_to_offline():
    def make_model(name, **_):
        raise RuntimeError("missing key")
    client = EvidenceExtractor(config(), make_model=make_model)
    assert client.offline is False
    assert_unavailable(client.extract(PROJECT, DOCUMENTS))


def test_real_model_without_a_key_gives_none():
    assert_unavailable(EvidenceExtractor(config()).extract(PROJECT, DOCUMENTS))


def test_logs_do_not_contain_error_messages_or_document_text(caplog):
    with caplog.at_level(logging.DEBUG, logger="mvp.llm"):
        for step in (ApiError(401), answer(parsed=None)):
            extractor(FakeChatModel(step))[0].extract(PROJECT, DOCUMENTS)
    assert "ApiError" in caplog.text and "401" in caplog.text
    for private in ("secret text", QUOTE, "Invented Name"):
        assert private not in caplog.text


# --- 4. Tokens, cost and budget ---

def test_budget_stops_further_calls():
    model = FakeChatModel(answer())
    client, _, _ = extractor(model, daily_budget_usd=0.0003)  # one call costs USD 0.00021
    assert client.extract(PROJECT, DOCUMENTS).backend == "live"
    assert client.extract(PROJECT, DOCUMENTS).backend == "live"  # now over the budget
    assert_unavailable(client.extract(PROJECT, DOCUMENTS))
    assert model.calls == 2
    assert client.tracker.cost_usd == pytest.approx(0.00042)
    assert (client.tracker.input_tokens, client.tracker.output_tokens) == (2000, 200)
    assert client.clients[0].breaker.state == "closed"


@pytest.mark.parametrize("budget", [0.0, -1.0, float("nan")])
def test_zero_or_invalid_budget_allows_no_calls(budget):
    primary, fallback = FakeChatModel(answer()), FakeChatModel(answer())
    client, _, _ = extractor(primary, fallback, daily_budget_usd=budget)
    assert_unavailable(client.extract(PROJECT, DOCUMENTS))
    assert primary.calls == fallback.calls == 0


def test_answer_in_the_wrong_format_still_counts_towards_the_budget():
    primary, fallback = FakeChatModel(answer(parsed=None)), FakeChatModel(answer())
    client, _, _ = extractor(primary, fallback, daily_budget_usd=0.0002)
    assert_unavailable(client.extract(PROJECT, DOCUMENTS))
    assert (primary.calls, fallback.calls) == (1, 0)


def test_missing_usage_data_stops_further_calls():
    model = FakeChatModel(answer(usage=None))
    client, _, _ = extractor(model)
    assert client.extract(PROJECT, DOCUMENTS).backend == "live"
    assert_unavailable(client.extract(PROJECT, DOCUMENTS))
    assert model.calls == 1


def test_budget_starts_again_on_a_new_day():
    today = [date(2026, 12, 1)]
    tracker = UsageTracker(0.0001, today=lambda: today[0])
    tracker.record(PRIMARY, USAGE)
    with pytest.raises(BudgetExceeded):
        tracker.check()
    today[0] = date(2026, 12, 2)
    tracker.check()
    assert (tracker.cost_usd, tracker.responses) == (0.0, 0)


def test_cost_uses_the_price_of_the_base_model():
    assert PRICES["gpt-4o-mini"] == (0.15, 0.60)
    assert cost_usd("openai:gpt-4o-mini-2024-07-18", 1_000_000, 1_000_000) == 0.75


@pytest.mark.parametrize("changes", [
    {"primary_model": "openai:unknown"}, {"fallback_model": "openai:unknown"}])
def test_model_without_a_price_is_rejected_at_startup(changes):
    with pytest.raises(ValueError, match="Add a price for openai:unknown"):
        EvidenceExtractor(config(**changes), make_model=lambda *a, **k: FakeChatModel(answer()))


# --- Offline backend ---

def test_offline_is_never_the_default(monkeypatch):
    monkeypatch.delenv("PMO_LLM_BACKEND", raising=False)
    assert Settings().llm_backend == "live"
    with pytest.raises(ValueError, match="PMO_LLM_BACKEND"):
        EvidenceExtractor(config(llm_backend="auto"))


def test_offline_backend_is_labelled_and_never_builds_a_model():
    def make_model(*args, **kwargs):
        raise AssertionError("The offline backend must not build a model")
    client = EvidenceExtractor(config(llm_backend="offline"), make_model=make_model)
    result = client.extract(PROJECT, DOCUMENTS)
    assert client.offline is True
    assert (result.backend, result.model, result.cost_usd) == ("offline", None, 0.0)
    assert result.evidence.rationale.startswith("Offline test mode")
    assert llm.OFFLINE_BANNER.startswith("OFFLINE TEST MODE")
    status = check_evidence(PROJECT, DOCUMENTS, result.evidence.model_dump())
    assert status["expected_date"] == "2027-10-04"


def email(text, day="2026-11-26", source_id="P-MAIL-1", kind="grid operator correspondence"):
    return {"source_id": source_id, "type": kind, "date": day, "text": text}


@pytest.mark.parametrize("documents, expected", [
    ([email("Commissioning is on 4 October 2027.")], "2027-10-04"),
    ([email("Der Anschluss erfolgt am 04.10.2027.")], "2027-10-04"),
    ([email("Die Inbetriebnahme am 1. Juni 2027 verschiebt sich auf den 4. Oktober 2027.")],
     "2027-10-04"),
    ([email("Die Inbetriebnahme bleibt am 1. Juni 2027.")], "2027-06-01"),
    ([email("Die Inbetriebnahme erfolgt 100 Tage nach dem Termin am 1. Juni 2027.")],
     "2027-09-09"),
    ([email("Die Inbetriebnahme ist am 5. Mai 2027.", "2026-11-01", "P-MAIL-0"),
      email(QUOTE)], "2027-10-04"),
    ([email("Die Inbetriebnahme ist noch offen. Die Begehung ist am 4. Mai 2027.")], None),
    ([email("Die Inbetriebnahme ist am 31. Februar 2027.")], None),
    ([email("Commissioning is on 4 October 2027.", kind="external e-mail")], None),
    ([], None),
])
def test_offline_backend_works_with_the_rules(documents, expected):
    evidence = extract_offline(PROJECT, documents).model_dump()
    assert check_evidence(PROJECT, documents, evidence)["expected_date"] == expected
