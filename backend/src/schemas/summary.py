"""
Summary schemas.

Request and response models for meeting summaries.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel

from src.schemas.common import SaarBaseSchema


class SummaryResponse(SaarBaseSchema):
    """Meeting summary."""
    id: UUID
    meeting_id: UUID
    summary_type: str
    content: str
    domain: Optional[str] = None
    model_used: str
    version: int
    status: str
    created_at: datetime


class SummaryGenerateRequest(BaseModel):
    """Request to generate a new summary for a meeting."""
    summary_type: str = "executive"
    force_regenerate: bool = False
