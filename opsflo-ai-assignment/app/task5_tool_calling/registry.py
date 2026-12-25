"""Allow-list of tools. Nothing outside this table can run."""
from typing import Callable, NamedTuple

from pydantic import BaseModel

from app.task5_tool_calling import schemas, tools


class Tool(NamedTuple):
    args: type[BaseModel]
    function: Callable[..., dict]
    description: str
    needs_llm: bool = False


REGISTRY: dict[str, Tool] = {
    "calculate_downtime": Tool(
        schemas.DowntimeArgs,
        tools.calculate_downtime,
        "Calculate equipment downtime cost from hours and cost per hour.",
    ),
    "estimate_repair_cost": Tool(
        schemas.RepairArgs,
        tools.estimate_repair_cost,
        "Calculate total repair cost from parts cost and labor cost.",
    ),
    "generate_summary": Tool(
        schemas.SummaryArgs,
        tools.generate_summary,
        "Summarize the text of a maintenance report.",
        needs_llm=True,
    ),
}


def tool_definitions() -> list[dict]:
    """Groq tool schemas generated from the Pydantic models."""
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": tool.description,
                "parameters": tool.args.model_json_schema(),
            },
        }
        for name, tool in REGISTRY.items()
    ]
