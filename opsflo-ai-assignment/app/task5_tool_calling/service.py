"""Native tool-calling workflow: select, validate, execute, report, audit."""
import json
import time
import uuid
from collections import Counter
from decimal import Decimal

from pydantic import ValidationError

from app.core.exceptions import (
    AppError,
    InvalidToolArgumentsError,
    LLMInvalidResponseError,
    UnknownToolError,
    ToolSelectionRejected,
)
from app.core.logging_config import AuditLogger
from app.task5_tool_calling.numbers import figures
from app.task5_tool_calling.prompts import FINAL_PROMPT, SYSTEM_PROMPT, RECOVERY_PROMPT
from app.task5_tool_calling.registry import REGISTRY, tool_definitions
from app.task5_tool_calling.schemas import DirectReply, ToolResponse


# One tool execution per request. The follow-up call uses tool_choice="none",
# and any further tool request is ignored.


def _direct_reply(reply: DirectReply, record: dict) -> ToolResponse:
    record["model_decision"] = reply.status
    if reply.status == "invalid_arguments":
        record["validation_errors"] = [{"field": "query", "issue": "Invalid hours or costs"}]
        raise InvalidToolArgumentsError("Hours and costs must be nonnegative.")
    if reply.status == "executable":
        # A valid operation still requires an actual native tool call.
        raise LLMInvalidResponseError("Groq did not return a usable tool call.")
    return ToolResponse(status=reply.status, message=reply.message)


def _recover(llm, query: str, record: dict) -> ToolResponse:
    """One classification attempt without tools. No recovery path executes a function."""
    record["recovery"] = "classification_only"
    schema = DirectReply.model_json_schema()
    for field in schema["properties"].values():
        field.pop("minLength", None)
        field.pop("maxLength", None)
    response = llm.complete(
        [{"role": "system", "content": RECOVERY_PROMPT}, {"role": "user", "content": query}],
        response_format={"type": "json_schema", "json_schema": {
            "name": "maintenance_decision", "strict": True, "schema": schema,
        }},
    )
    if response.tool_calls:
        raise LLMInvalidResponseError()
    try:
        decision = DirectReply.model_validate_json(response.content or "")
    except ValidationError as exc:
        raise LLMInvalidResponseError() from exc
    return _direct_reply(decision, record)


def _template(name: str, result: dict) -> str:
    if name == "calculate_downtime":
        return f"The total downtime cost is {result['total_cost']}."
    if name == "estimate_repair_cost":
        return f"The total repair cost is {result['total_cost']}."
    return result["summary"]


def _final_message(llm, messages, call, name, result) -> tuple[str, str]:
    """Ask the model to phrase the result; fall back if it fails or alters figures."""
    follow_up = [
        {"role": "system", "content": FINAL_PROMPT},
        messages[1],
        {
            "role": "assistant",
            "tool_calls": [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {"name": name, "arguments": call.function.arguments},
                }
            ],
        },
        {"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)},
    ]
    try:
        reply = llm.complete(follow_up, tools=tool_definitions(), tool_choice="none")
        text = (reply.content or "").strip()
    except AppError:
        return _template(name, result), "template"

    expected = _template(name, result)
    return (text, "model") if text == expected else (expected, "template")


def _run(llm, query: str, record: dict) -> ToolResponse:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": query},
    ]
    try:
        message = llm.complete(messages, tools=tool_definitions(), tool_choice="auto")
    except ToolSelectionRejected as exc:
        record.update(provider_code=exc.provider_code, model_decision="selection_rejected")
        return _recover(llm, query, record)
    calls = message.tool_calls or []
    record["model_decision"] = [c.function.name for c in calls] or "no_tool"

    if not calls:
        try:
            decision = DirectReply.model_validate_json(message.content or "")
        except ValidationError:
            return _recover(llm, query, record)
        return _direct_reply(decision, record)
    if len(calls) > 1:
        return ToolResponse(
            status="clarification_needed",
            message="Please ask for one calculation or summary at a time.",
        )

    call = calls[0]
    name = call.function.name
    record["selected_tool"] = name
    tool = REGISTRY.get(name)
    if tool is None:
        raise UnknownToolError()

    try:
        raw = json.loads(call.function.arguments)
    except (json.JSONDecodeError, TypeError) as exc:
        raise InvalidToolArgumentsError("Tool arguments were not valid JSON.") from exc

    try:
        args = tool.args.model_validate(raw)
    except ValidationError as exc:
        errors = exc.errors()
        details = [
            {"field": ".".join(map(str, e["loc"])), "issue": e["msg"]} for e in errors
        ]
        record["validation_errors"] = details
        if all(e["type"] == "missing" for e in errors):
            missing = ", ".join(d["field"] for d in details)
            return ToolResponse(
                status="clarification_needed",
                selected_tool=name,
                message=f"Please provide: {missing}.",
            )
        raise InvalidToolArgumentsError(details=details) from exc

    values = args.model_dump()
    arguments = {
        k: int(v) if isinstance(v, float) and v.is_integer() else v for k, v in values.items()
    }
    record["arguments"] = arguments

    if tool.needs_llm:
        report = values["report_text"].strip()
        if not report or report not in query:
            return ToolResponse(status="clarification_needed", selected_tool=name,
                                message="Please provide the exact report text.")
    else:
        required = Counter(Decimal(str(value)) for value in values.values())
        supplied = figures(query)
        if any(value < 0 for value in supplied):
            record["validation_errors"] = [{"field": "query", "issue": "Negative value"}]
            raise InvalidToolArgumentsError("Hours and costs must be nonnegative.")
        if not required <= supplied:
            return ToolResponse(status="clarification_needed", selected_tool=name,
                                message="Please state each required value separately in digits.")

    result = tool.function(**values, llm=llm) if tool.needs_llm else tool.function(**values)
    record["result"] = result
    text, record["message_source"] = _final_message(llm, messages, call, name, result)
    return ToolResponse(
        status="success", selected_tool=name, arguments=arguments, result=result, message=text
    )


def execute(llm, audit: AuditLogger, query: str) -> tuple[str, ToolResponse]:
    request_id = str(uuid.uuid4())
    started = time.perf_counter()
    record = {"request_id": request_id, "model": llm.model, "query": query[:2000],
              "model_decision": None, "selected_tool": None, "arguments": None,
              "result": None, "final_response": None, "validation_errors": None}
    try:
        response = _run(llm, query, record)
        record["status"] = response.status
        record["final_response"] = response.message
        return request_id, response
    except Exception as exc:
        record["status"] = "error"
        record["error"] = getattr(exc, "code", type(exc).__name__)
        record["final_response"] = getattr(exc, "message", "Unexpected error.")
        raise
    finally:
        record["duration_ms"] = round((time.perf_counter() - started) * 1000, 2)
        audit.write(record)
