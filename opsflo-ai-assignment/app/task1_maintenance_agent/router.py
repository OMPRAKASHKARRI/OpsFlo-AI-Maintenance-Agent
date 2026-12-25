"""HTTP layer for complaints."""
from fastapi import APIRouter, Depends, Path, Query, Request

from app.core.exceptions import NotFoundError
from app.task1_maintenance_agent import service
from app.task1_maintenance_agent.repository import ComplaintRepository
from app.task1_maintenance_agent.schemas import (
    Category,
    ComplaintCreate,
    ComplaintOut,
    ComplaintPage,
    Priority,
)

router = APIRouter(prefix="/api/v1/complaints", tags=["Task 1: Maintenance"])


def get_repository(request: Request):
    with request.app.state.session_factory() as session:
        yield ComplaintRepository(session)


@router.post("", response_model=ComplaintOut, status_code=201)
def create(body: ComplaintCreate, request: Request, repo=Depends(get_repository)):
    return service.create_complaint(request.app.state.llm, repo, body.complaint)


@router.get("", response_model=ComplaintPage)
def list_complaints(
    page: int = Query(1, ge=1, le=100_000),
    page_size: int = Query(10, ge=1, le=100),
    category: Category | None = None,
    priority: Priority | None = None,
    repo=Depends(get_repository),
):
    items, total = repo.list(page, page_size, category, priority)
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.get("/{complaint_id}", response_model=ComplaintOut)
def get_complaint(complaint_id: int = Path(ge=1, le=2**31), repo=Depends(get_repository)):
    record = repo.get(complaint_id)
    if record is None:
        raise NotFoundError("Complaint not found.")
    return record
