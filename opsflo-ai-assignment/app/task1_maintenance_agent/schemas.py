"""Request, model-output and response models for complaints."""
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_COMPLAINT_LENGTH = 2000
Category = Literal["Electrical", "Mechanical", "Sensor", "Unknown"]
Priority = Literal["Low", "Medium", "High"]


class ComplaintCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    complaint: str = Field(min_length=1, max_length=MAX_COMPLAINT_LENGTH)


class Classification(BaseModel):
    """What the LLM must return."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    category: Category
    priority: Priority
    reason: str = Field(min_length=1, max_length=500)


class ComplaintOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    complaint: str
    category: Category
    priority: Priority
    reason: str
    created_at: datetime

    @field_validator("created_at")
    @classmethod
    def as_utc(cls, value: datetime) -> datetime:
        # SQLite drops the timezone; everything is stored as UTC.
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


class ComplaintPage(BaseModel):
    items: list[ComplaintOut]
    total: int
    page: int
    page_size: int
