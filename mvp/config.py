"""Settings read from environment variables. Secrets stay in .env and are never logged."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


DEFAULT_PRIMARY = "openai:gpt-6-luna"
DEFAULT_FALLBACK = "openai:gpt-5.4-mini"


def _bool(name, default):
    value = os.getenv(name)
    return default if value in (None, "") else value.strip().lower() in ("1", "true", "yes")


def _temperature(name, default):
    """A number, or None for "none". None means that the parameter is not sent."""
    value = (os.getenv(name) or "").strip().lower()
    if value == "none":
        return None
    return float(value) if value else default


@dataclass(frozen=True)
class Settings:
    # "live" calls the LLM. "offline" uses text patterns, only for tests and for running the
    # UI without a key. It must be set explicitly, so a missing key never turns it on.
    llm_backend: str = field(default_factory=lambda: os.getenv("PMO_LLM_BACKEND") or "live")
    # Chosen on the dev split on 2026-12-02 (see docs/DECISIONS.md). gpt-6-luna rejects
    # temperature 0, so by default no temperature is sent and the reasoning effort is
    # "none". These two defaults apply only while PMO_PRIMARY_MODEL is not set, because
    # other models, such as gpt-4o-mini, reject a reasoning effort.
    primary_model: str = field(default_factory=lambda: os.getenv("PMO_PRIMARY_MODEL")
                               or DEFAULT_PRIMARY)
    fallback_model: str = field(default_factory=lambda: os.getenv("PMO_FALLBACK_MODEL")
                                or DEFAULT_FALLBACK)
    # Set to "none" for models that reject the temperature parameter.
    temperature: float | None = field(default_factory=lambda: _temperature(
        "PMO_TEMPERATURE", None if not os.getenv("PMO_PRIMARY_MODEL") else 0.0))
    fallback_temperature: float | None = field(
        default_factory=lambda: _temperature("PMO_FALLBACK_TEMPERATURE", 0.0))
    # Reasoning effort for the primary model. Empty means that the parameter is not sent.
    reasoning_effort: str = field(default_factory=lambda: (
        os.getenv("PMO_REASONING_EFFORT")
        or ("none" if not os.getenv("PMO_PRIMARY_MODEL") else "")).strip().lower())
    llm_timeout_s: float = field(default_factory=lambda: float(
        os.getenv("PMO_LLM_TIMEOUT_S") or 60))
    # Retrieval. All models run locally (see mvp/retrieval.py).
    # "multilingual" (default) or "english" (Chroma's default model, for comparison).
    embedding: str = field(default_factory=lambda: os.getenv("PMO_EMBEDDING") or "multilingual")
    # The document type the search is limited to, or "none" for all documents.
    retrieval_filter: str = field(default_factory=lambda: os.getenv("PMO_RETRIEVAL_FILTER")
                                  or "grid operator correspondence")
    # "auto" (Cohere if COHERE_API_KEY is set, else the multilingual cross-encoder),
    # "cohere", "cross-encoder", "cross-encoder-en" or "none".
    reranker: str = field(default_factory=lambda: os.getenv("PMO_RERANKER") or "auto")
    retrieve_k: int = field(default_factory=lambda: int(os.getenv("PMO_RETRIEVE_K") or 8))
    rerank_k: int = field(default_factory=lambda: int(os.getenv("PMO_RERANK_K") or 4))
    # Personal data
    redact_pii: bool = field(default_factory=lambda: _bool("PMO_REDACT_PII", True))
    # Status thresholds in days of buffer before the deadline (estimates, as in Round 1)
    red_below: int = 30
    amber_below: int = 90
    # Budget in USD per UTC day (estimate). It is kept in memory, so a restart resets it.
    daily_budget_usd: float = field(default_factory=lambda: float(
        os.getenv("PMO_DAILY_BUDGET_USD") or 1.0))
    data_file: Path = ROOT / "data/project_documents_v2_synthetic.json"
    # "dev" or "test" shows only that part of the synthetic data. Empty shows all projects.
    project_split: str = field(default_factory=lambda: (
        os.getenv("PMO_PROJECT_SPLIT") or "").strip().lower())
    # Decision log, checkpoints and export. Git ignores only the default folder, mvp/runtime/.
    runtime_dir: Path = field(default_factory=lambda: Path(
        os.getenv("PMO_RUNTIME_DIR") or ROOT / "mvp/runtime"))
    # Optional key for mvp/api.py. If set, every request except /health must send it in the
    # X-API-Key header. Never shown in logs or reprs.
    api_key: str = field(default_factory=lambda: os.getenv("PMO_API_KEY") or "", repr=False)

    @property
    def db_file(self):
        return self.runtime_dir / "pmo.sqlite"

    @property
    def checkpoint_file(self):
        return self.runtime_dir / "checkpoints.sqlite"

    @property
    def export_file(self):
        return self.runtime_dir / "decisions_export.csv"

    def __post_init__(self):
        if self.project_split not in ("", "dev", "test"):
            raise ValueError("PMO_PROJECT_SPLIT must be dev, test or empty")
        if self.embedding not in ("multilingual", "english"):
            raise ValueError("PMO_EMBEDDING must be multilingual or english")
        if self.reranker not in ("auto", "cohere", "cross-encoder", "cross-encoder-en", "none"):
            raise ValueError("PMO_RERANKER must be auto, cohere, cross-encoder, "
                             "cross-encoder-en or none")

    def has_openai(self):
        return bool(os.getenv("OPENAI_API_KEY"))


def settings():
    return Settings()
