"""Offline fixtures. FakeLLM stands in for Groq; no network is used."""
import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def reply(content=None, tool_calls=None):
    return SimpleNamespace(content=content, tool_calls=tool_calls)


def tool_call(name, arguments, call_id="call_1"):
    raw = arguments if isinstance(arguments, str) else json.dumps(arguments)
    return SimpleNamespace(id=call_id, function=SimpleNamespace(name=name, arguments=raw))


def classification(category="Electrical", priority="High", reason="Test reason."):
    return reply(json.dumps({"category": category, "priority": priority, "reason": reason}))


class FakeLLM:
    model = "fake-model"

    def __init__(self):
        self.queue, self.calls = [], []

    def complete(self, messages, **options):
        self.calls.append((messages, options))
        item = self.queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


@pytest.fixture
def llm():
    return FakeLLM()


@pytest.fixture
def settings(tmp_path):
    return Settings(
        database_url=f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        audit_log_path=str(tmp_path / "audit.jsonl"),
    )


@pytest.fixture
def client(settings, llm):
    with TestClient(create_app(settings, llm)) as test_client:
        yield test_client
