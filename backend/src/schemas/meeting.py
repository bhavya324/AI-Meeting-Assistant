"""
Meeting schemas.

Request and response models for meeting CRUD, status management,
and related transcript/summary data.
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field

from src.schemas.common import SaarBaseSchema


class MeetingCreateRequest(BaseModel):
    """Create a new meeting session."""
    title: str = Field(min_length=1, max_length=500)
    description: Optional[str] = None
    platform: str = Field(pattern="^(google_meet|teams|zoom)$")
    language: str = Field(default="hi-en", max_length=20)


class MeetingUpdateRequest(BaseModel):
    """Update meeting details."""
    title: Optional[str] = Field(default=None, max_length=500)
    description: Optional[str] = None
    platform: Optional[str] = Field(default=None, pattern="^(google_meet|teams|zoom)$")


class MeetingResponse(SaarBaseSchema):
    """Full meeting response."""
    id: UUID
    title: str
    description: Optional[str] = None
    platform: str
    status: str
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    participant_count: Optional[int] = None
    language: str
    org_id: UUID
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime


class MeetingListResponse(SaarBaseSchema):
    """Compact meeting for list views."""
    id: UUID
    title: str
    platform: str
    status: str
    started_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    participant_count: Optional[int] = None
    created_at: datetime


class MeetingStatusUpdate(BaseModel):
    """Update meeting recording status."""
    status: str = Field(pattern="^(recording|processing|completed|failed)$")


class SpeakerMapRequest(BaseModel):
    """Map speaker ID to a human-readable name."""
    speaker_id: str
    speaker_label: str
    speaker_email: Optional[str] = None


class SpeakerMapResponse(SaarBaseSchema):
    """Speaker mapping response."""
    id: UUID
    meeting_id: UUID
    speaker_id: str
    speaker_label: str
    speaker_email: Optional[str] = None
