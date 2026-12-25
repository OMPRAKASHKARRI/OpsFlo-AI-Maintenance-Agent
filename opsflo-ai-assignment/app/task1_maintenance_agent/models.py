"""ORM model for stored complaints."""
from datetime import datetime, timezone

from sqlalchemy import CheckConstraint, DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.connection import Base


class Complaint(Base):
    __tablename__ = "maintenance_complaints"
    __table_args__ = (
        CheckConstraint("category IN ('Electrical','Mechanical','Sensor','Unknown')"),
        CheckConstraint("priority IN ('Low','Medium','High')"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    complaint: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(20), index=True)
    priority: Mapped[str] = mapped_column(String(10), index=True)
    reason: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
