"""
Action item schemas.

Request and response models for AI-extracted action items and approval workflow.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from src.schemas.common import SaarBaseSchema


class ActionItemResponse(SaarBaseSchema):
    """Action item extracted from a meeting."""
    id: UUID
    meeting_id: UUID
    content: str
    assignee_name: Optional[str] = None
    assignee_id: Optional[UUID] = None
    priority: str
    status: str
    due_date: Optional[datetime] = None
    confidence: Optional[float] = None
    is_approved: bool
    sequence_number: int
    task_id: Optional[UUID] = None
    created_at: datetime


class ActionItemUpdateRequest(BaseModel):
    """Update an action item during review."""
    content: Optional[str] = None
    assignee_name: Optional[str] = None
    assignee_id: Optional[UUID] = None
    priority: Optional[str] = Field(default=None, pattern="^(low|medium|high|critical)$")
    due_date: Optional[datetime] = None


class ActionItemApproveRequest(BaseModel):
    """Approve or reject an action item."""
    is_approved: bool
    create_task: bool = True


class ActionItemBulkApproveRequest(BaseModel):
    """Bulk approve/reject action items."""
    action_item_ids: list[UUID]
    is_approved: bool
    create_tasks: bool = True
