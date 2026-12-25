"""Strict argument models and the API response."""
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

# strict=True rejects booleans and numeric strings; integers are still accepted.
Amount = Annotated[float, Field(ge=0, le=1e12, allow_inf_nan=False)]


class StrictArgs(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class DowntimeArgs(StrictArgs):
    hours: Annotated[float, Field(ge=0, le=1e6, allow_inf_nan=False)]
    cost_per_hour: Amount


class RepairArgs(StrictArgs):
    parts_cost: Amount
    labor_cost: Amount


class SummaryArgs(StrictArgs):
    report_text: str = Field(min_length=1, max_length=8000)


class ToolRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    query: str = Field(min_length=1, max_length=10_000)


class DirectReply(StrictArgs):
    """Model reply when it calls no tool."""

    status: Literal["clarification_needed", "no_tool", "invalid_arguments", "executable"]
    message: str = Field(min_length=1, max_length=1000)


class ToolResponse(BaseModel):
    status: Literal["success", "clarification_needed", "no_tool"]
    selected_tool: str | None = None
    arguments: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    message: str
