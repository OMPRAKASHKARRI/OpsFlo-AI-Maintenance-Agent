"""Task 1 with a mocked model: tests the plumbing, not the model's accuracy."""
import pytest
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from conftest import classification, reply

URL = "/api/v1/complaints"


@pytest.mark.parametrize("text, category, priority", [
    ("Motor wiring is damaged", "Electrical", "High"),
    ("Conveyor belt is making noise", "Mechanical", "Medium"),
    ("Temperature sensor has failed", "Sensor", "Medium"),
    ("Machine is overheating", "Unknown", "High"),
    ("Something is wrong with the machine", "Unknown", "Medium"),
])
def test_scenarios_are_stored_and_retrieved(client, llm, text, category, priority):
    llm.queue.append(classification(category, priority))
    created = client.post(URL, json={"complaint": text})
    assert created.status_code == 201
    body = created.json()
    assert (body["category"], body["priority"]) == (category, priority)
    assert body["created_at"].endswith(("Z", "+00:00"))
    assert client.get(f"{URL}/{body['id']}").json() == body


@pytest.mark.parametrize("payload", [
    {"complaint": ""}, {"complaint": "   "}, {"complaint": "x" * 2001}, {},
])
def test_bad_input_is_rejected_without_calling_the_model(client, llm, payload):
    assert client.post(URL, json=payload).status_code == 422
    assert llm.calls == []


@pytest.mark.parametrize("content", [
    "not json",
    None,
    '{"category": "Plumbing", "priority": "High", "reason": "x"}',
    '{"category": "Sensor", "priority": "Urgent", "reason": "x"}',
    '{"category": "Sensor"}',
])
def test_invalid_model_output_is_not_stored(client, llm, content):
    llm.queue.append(reply(content))
    assert client.post(URL, json={"complaint": "Broken"}).status_code == 502
    assert client.get(URL).json()["total"] == 0


def test_database_failure_rolls_back(client, llm, monkeypatch):
    rolled_back = []

    def fail(self):
        raise OperationalError("insert", {}, Exception("disk"))

    monkeypatch.setattr(Session, "commit", fail)
    monkeypatch.setattr(Session, "rollback", lambda self: rolled_back.append(True))
    llm.queue.append(classification())
    response = client.post(URL, json={"complaint": "Sparks"})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_error"
    assert rolled_back


def test_filters_and_pagination(client, llm):
    for category, priority in [("Electrical", "High"), ("Sensor", "Low"), ("Sensor", "High")]:
        llm.queue.append(classification(category, priority))
        client.post(URL, json={"complaint": "Fault"})
    assert client.get(URL, params={"category": "Sensor"}).json()["total"] == 2
    assert client.get(URL, params={"category": "Sensor", "priority": "High"}).json()["total"] == 1
    page = client.get(URL, params={"page": 2, "page_size": 2}).json()
    assert (page["total"], len(page["items"])) == (3, 1)


@pytest.mark.parametrize("complaint_id, status", [("999", 404), ("0", 422), ("abc", 422)])
def test_invalid_complaint_id(client, complaint_id, status):
    assert client.get(f"{URL}/{complaint_id}").status_code == status
