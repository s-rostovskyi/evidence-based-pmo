"""Shared test setup: no network access, no API keys and no tracing."""
import socket

import pytest


@pytest.fixture(autouse=True)
def no_real_calls(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Network access is not allowed in tests")
    for method in ("connect", "connect_ex"):
        monkeypatch.setattr(socket.socket, method, blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    # Empty values also stop subprocesses from loading the keys from .env.
    for name in ("OPENAI_API_KEY", "LANGSMITH_API_KEY"):
        monkeypatch.setenv(name, "")
    for name in ("LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2"):
        monkeypatch.setenv(name, "false")
