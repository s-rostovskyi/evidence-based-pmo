"""Shared test setup: no outside network access, no API keys and no tracing."""
import socket

import pytest


@pytest.fixture(autouse=True)
def no_real_calls(monkeypatch):
    def blocked(*args, **kwargs):
        raise AssertionError("Network access is not allowed in tests")

    def local_only(method):
        def connect(self, address):
            # On Windows, asyncio needs an internal connection on this computer.
            if not (isinstance(address, tuple) and address[0] in ("127.0.0.1", "::1")):
                blocked()
            return method(self, address)
        return connect
    for name in ("connect", "connect_ex"):
        monkeypatch.setattr(socket.socket, name, local_only(getattr(socket.socket, name)))
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    # Empty values also stop subprocesses from loading the keys from .env.
    for name in ("OPENAI_API_KEY", "LANGSMITH_API_KEY"):
        monkeypatch.setenv(name, "")
    for name in ("LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2"):
        monkeypatch.setenv(name, "false")
