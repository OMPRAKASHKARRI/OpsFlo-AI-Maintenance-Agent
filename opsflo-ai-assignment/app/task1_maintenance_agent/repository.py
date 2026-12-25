"""Database reads and writes. Failed transactions are rolled back."""
import logging

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.exceptions import DatabaseError
from app.task1_maintenance_agent.models import Complaint

logger = logging.getLogger(__name__)


class ComplaintRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, **fields) -> Complaint:
        record = Complaint(**fields)
        try:
            self.session.add(record)
            self.session.commit()
        except SQLAlchemyError as exc:
            self.session.rollback()
            logger.error("Insert failed: %s", type(exc).__name__)
            raise DatabaseError() from exc
        return record

    def get(self, complaint_id: int) -> Complaint | None:
        try:
            return self.session.get(Complaint, complaint_id)
        except SQLAlchemyError as exc:
            raise DatabaseError() from exc

    def list(self, page: int, page_size: int, category: str | None, priority: str | None):
        filters = []
        if category:
            filters.append(Complaint.category == category)
        if priority:
            filters.append(Complaint.priority == priority)
        try:
            total = self.session.scalar(select(func.count(Complaint.id)).where(*filters))
            query = (
                select(Complaint)
                .where(*filters)
                .order_by(Complaint.id.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            return list(self.session.scalars(query)), total
        except SQLAlchemyError as exc:
            raise DatabaseError() from exc
