"""
Task schemas.

Request and response models for task CRUD, subtasks, attachments, and reminders.
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field

from src.schemas.common import SaarBaseSchema


class SubtaskResponse(SaarBaseSchema):
    id: UUID
    title: str
    description: Optional[str] = None
    is_completed: bool
    sequence_number: int


class SubtaskCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: Optional[str] = None


class TaskCreateRequest(BaseModel):
    """Create a new task."""
    title: str = Field(min_length=1, max_length=500)
    description: Optional[str] = None
    priority: str = Field(default="medium", pattern="^(low|medium|high|critical)$")
    due_date: Optional[datetime] = None
    assignee_id: Optional[UUID] = None
    meeting_id: Optional[UUID] = None
    tags: Optional[str] = None
    estimated_hours: Optional[int] = None
    subtasks: List[SubtaskCreateRequest] = []


class TaskUpdateRequest(BaseModel):
    """Update task fields."""
    title: Optional[str] = Field(default=None, max_length=500)
    description: Optional[str] = None
    status: Optional[str] = Field(default=None, pattern="^(open|in_progress|review|completed|cancelled)$")
    priority: Optional[str] = Field(default=None, pattern="^(low|medium|high|critical)$")
    due_date: Optional[datetime] = None
    assignee_id: Optional[UUID] = None
    tags: Optional[str] = None
    estimated_hours: Optional[int] = None


class TaskAttachmentResponse(SaarBaseSchema):
    id: UUID
    filename: str
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    created_at: datetime


class TaskReminderResponse(SaarBaseSchema):
    id: UUID
    remind_at: datetime
    message: Optional[str] = None
    is_sent: bool


class TaskReminderCreateRequest(BaseModel):
    remind_at: datetime
    message: Optional[str] = None


class TaskResponse(SaarBaseSchema):
    """Full task response with subtasks."""
    id: UUID
    title: str
    description: Optional[str] = None
    status: str
    priority: str
    due_date: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    assignee_id: Optional[UUID] = None
    created_by_id: Optional[UUID] = None
    meeting_id: Optional[UUID] = None
    org_id: UUID
    tags: Optional[str] = None
    estimated_hours: Optional[int] = None
    subtasks: List[SubtaskResponse] = []
    attachments: List[TaskAttachmentResponse] = []
    reminders: List[TaskReminderResponse] = []
    created_at: datetime
    updated_at: datetime


class TaskListResponse(SaarBaseSchema):
    """Compact task for list views."""
    id: UUID
    title: str
    status: str
    priority: str
    due_date: Optional[datetime] = None
    assignee_id: Optional[UUID] = None
    meeting_id: Optional[UUID] = None
    created_at: datetime
