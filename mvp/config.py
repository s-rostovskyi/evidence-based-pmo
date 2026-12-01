"""Settings read from environment variables. Secrets stay in .env and are never logged."""
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def _bool(name, default):
    value = os.getenv(name)
    return default if value in (None, "") else value.strip().lower() in ("1", "true", "yes")


@dataclass(frozen=True)
class Settings:
    # LLM. "offline" uses a rule-based stand-in for tests and demos without a key.
    llm_backend: str = field(default_factory=lambda: os.getenv("PMO_LLM_BACKEND") or "auto")
    # Temporary default: OpenAI lists gpt-4o-mini as deprecated. Replace before evaluation.
    primary_model: str = field(default_factory=lambda: os.getenv("PMO_PRIMARY_MODEL")
                               or "openai:gpt-4o-mini")
    fallback_model: str = field(default_factory=lambda: os.getenv("PMO_FALLBACK_MODEL") or "")
    # Retrieval
    reranker: str = field(default_factory=lambda: os.getenv("PMO_RERANKER") or "auto")
    retrieve_k: int = field(default_factory=lambda: int(os.getenv("PMO_RETRIEVE_K") or 8))
    rerank_k: int = field(default_factory=lambda: int(os.getenv("PMO_RERANK_K") or 4))
    # Personal data
    redact_pii: bool = field(default_factory=lambda: _bool("PMO_REDACT_PII", True))
    # Status thresholds in days of buffer before the deadline (estimates, as in Round 1)
    red_below: int = 30
    amber_below: int = 90
    # Cost guard (USD per process run, estimate)
    daily_budget_usd: float = field(default_factory=lambda: float(
        os.getenv("PMO_DAILY_BUDGET_USD") or 1.0))
    data_file: Path = ROOT / "data/project_documents_v2_synthetic.json"
    db_file: Path = field(default_factory=lambda: Path(
        os.getenv("PMO_DB_FILE") or ROOT / "mvp/runtime/pmo.sqlite"))

    def has_openai(self):
        return bool(os.getenv("OPENAI_API_KEY"))


def settings():
    return Settings()
