"""The Python functions the model may request."""
from decimal import ROUND_HALF_UP, Decimal

from app.core.exceptions import LLMInvalidResponseError
from app.task5_tool_calling.numbers import numbers_in
from app.task5_tool_calling.prompts import SUMMARY_PROMPT


def as_number(value: Decimal) -> int | float:
    return int(value) if value == value.to_integral_value() else float(value)


def _money(value: Decimal) -> int | float:
    return as_number(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def calculate_downtime(hours: float, cost_per_hour: float) -> dict:
    return {"total_cost": _money(Decimal(str(hours)) * Decimal(str(cost_per_hour)))}


def estimate_repair_cost(parts_cost: float, labor_cost: float) -> dict:
    return {"total_cost": _money(Decimal(str(parts_cost)) + Decimal(str(labor_cost)))}


def generate_summary(report_text: str, llm) -> dict:
    message = llm.complete(
        [
            {"role": "system", "content": SUMMARY_PROMPT},
            {"role": "user", "content": f"<report>\n{report_text}\n</report>"},
        ]
    )
    summary = (message.content or "").strip()
    if not summary or not numbers_in(summary) <= numbers_in(report_text):
        raise LLMInvalidResponseError("The summary was empty or added figures not in the report.")
    return {"summary": summary}
