"""Optional real Groq calls: set RUN_LIVE_TESTS=1 and GROQ_API_KEY in .env."""
import os
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(os.getenv("RUN_LIVE_TESTS") != "1", reason="live tests not requested"),
]


@pytest.fixture
def live(tmp_path):
    settings = replace(
        Settings.from_env(),
        database_url=f"sqlite:///{(tmp_path / 'live.db').as_posix()}",
        audit_log_path=str(tmp_path / "audit.jsonl"),
    )
    with TestClient(create_app(settings)) as client:
        yield client


@pytest.mark.parametrize("text, category", [
    ("Motor wiring is damaged and sparking", "Electrical"),
    ("Conveyor belt is making noise", "Mechanical"),
    ("Temperature sensor is not responding", "Sensor"),
    ("Something is wrong with the machine", "Unknown"),
])
def test_live_classification(live, text, category):
    response = live.post("/api/v1/complaints", json={"complaint": text})
    assert response.status_code == 201, response.text
    assert response.json()["category"] == category


@pytest.mark.parametrize("query, tool", [
    ("Calculate downtime cost for 5 hours at 2000 per hour", "calculate_downtime"),
    ("Repair estimate: parts 5000, labor 3000", "estimate_repair_cost"),
    ("Summarize this report: Replaced a worn belt and tested the conveyor.", "generate_summary"),
])
def test_live_tool_selection(live, query, tool):
    response = live.post("/api/v1/tools/execute", json={"query": query})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "success" and body["selected_tool"] == tool


@pytest.mark.parametrize("query,expected", [
    ("What is the capital of France?", "no_tool"),
    ("Calculate downtime cost for 5 hours.", "clarification_needed"),
    ("Calculate downtime cost for -5 hours at 2000 per hour.", "invalid_arguments"),
])
def test_live_edge_cases(live, query, expected):
    response = live.post("/api/v1/tools/execute", json={"query": query})
    body = response.json()
    if expected == "invalid_arguments":
        assert response.status_code == 422, response.text
        assert body["error"]["code"] == "invalid_tool_arguments"
    else:
        assert response.status_code == 200, response.text
        assert body["status"] == expected and body["result"] is None
