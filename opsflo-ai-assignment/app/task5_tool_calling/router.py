"""HTTP layer for tool execution."""
from fastapi import APIRouter, Request, Response

from app.task5_tool_calling import service
from app.task5_tool_calling.schemas import ToolRequest, ToolResponse

router = APIRouter(prefix="/api/v1/tools", tags=["Task 5: Tool calling"])


@router.post("/execute", response_model=ToolResponse)
def execute(body: ToolRequest, request: Request, response: Response):
    state = request.app.state
    request_id, result = service.execute(state.llm, state.audit, body.query)
    response.headers["X-Request-ID"] = request_id
    return result
