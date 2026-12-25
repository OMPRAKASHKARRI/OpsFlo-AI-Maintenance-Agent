"""Simulate provider errors at the SDK boundary, including the HTTP 400 path."""
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import groq
import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.shared.groq_client import GroqClient
from conftest import reply


@pytest.fixture
def rejected(settings, monkeypatch):
    sdk = GroqClient(replace(settings, groq_api_key="offline-test"))
    calls = []

    def simulate(query, content, code="tool_use_failed"):
        def create(**kwargs):
            calls.append(kwargs)
            if len(calls) == 1:
                request = httpx.Request("POST", "https://api.groq.com/")
                raise groq.BadRequestError("Rejected", response=httpx.Response(400, request=request),
                                           body={"error": {"code": code, "failed_generation": "PRIVATE"}} if code == "model_decommissioned" else {"code": code, "failed_generation": "PRIVATE"})
            assert len(calls) == 2
            assert "tools" not in kwargs and "tool_choice" not in kwargs
            assert kwargs["response_format"]["json_schema"]["strict"]
            return SimpleNamespace(choices=[SimpleNamespace(message=reply(content))])

        monkeypatch.setattr(sdk._client.chat.completions, "create", create)
        with TestClient(create_app(settings, sdk)) as client:
            return client.post("/api/v1/tools/execute", json={"query": query}), calls

    return simulate


@pytest.mark.parametrize("query,decision,http_status", [
    ("Calculate downtime cost for -5 hours at 2000 per hour.", "invalid_arguments", 422),
    ("Calculate downtime cost for 5 hours.", "clarification_needed", 200),
    ("What is the capital of France?", "no_tool", 200),
])
def test_recover_without_execution(rejected, settings, query, decision, http_status, caplog):
    response, calls = rejected(query, json.dumps({"status": decision, "message": "Check input."}))
    assert response.status_code == http_status
    assert len(calls) == 2
    if http_status == 422:
        assert response.json()["error"]["code"] == "invalid_tool_arguments"
    else:
        assert response.json()["status"] == decision
    audit = json.loads(Path(settings.audit_log_path).read_text())
    assert audit["result"] is None and audit["selected_tool"] is None
    assert audit["model_decision"] == decision and audit["provider_code"] == "tool_use_failed"
    assert "PRIVATE" not in caplog.text + response.text + str(audit)


@pytest.mark.parametrize("content", ["bad json", '{"status":"success","message":"42"}',
                                     '{"status":"executable","message":"ready"}'])
def test_recovery_cannot_execute(rejected, content):
    response, calls = rejected("Repair with parts 10 and labor 20", content)
    assert response.status_code == 502 and len(calls) == 2


def test_configuration_failure_is_visible(rejected):
    response, calls = rejected("Hello", "", "model_decommissioned")
    assert response.status_code == 502 and len(calls) == 1
