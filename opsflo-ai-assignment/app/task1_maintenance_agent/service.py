"""Complaint classification workflow."""
import json

from pydantic import ValidationError

from app.core.exceptions import LLMInvalidResponseError
from app.task1_maintenance_agent.prompts import CLASSIFICATION_PROMPT
from app.task1_maintenance_agent.repository import ComplaintRepository
from app.task1_maintenance_agent.schemas import Classification


def _response_format() -> dict:
    schema = Classification.model_json_schema()
    for prop in schema["properties"].values():
        # Length limits are enforced by Pydantic, not by the decoder.
        prop.pop("minLength", None)
        prop.pop("maxLength", None)
    return {
        "type": "json_schema",
        "json_schema": {"name": "classification", "strict": True, "schema": schema},
    }


def classify(llm, complaint: str) -> Classification:
    message = llm.complete(
        [
            {"role": "system", "content": CLASSIFICATION_PROMPT},
            {"role": "user", "content": json.dumps({"complaint": complaint})},
        ],
        response_format=_response_format(),
    )
    try:
        return Classification.model_validate_json(message.content or "")
    except ValidationError as exc:
        # No fallback classification: nothing is stored.
        raise LLMInvalidResponseError() from exc


def create_complaint(llm, repository: ComplaintRepository, complaint: str):
    result = classify(llm, complaint)
    return repository.create(complaint=complaint, **result.model_dump())
