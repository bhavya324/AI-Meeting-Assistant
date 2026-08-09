"""
Meeting management service.

Handles meeting CRUD, lifecycle status transitions, and recording coordination.
"""

from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import NotFoundException, ValidationException
from src.core.redis import set_meeting_status
from src.repositories.meeting_repository import MeetingRepository
from src.schemas.meeting import (
    MeetingCreateRequest, MeetingListResponse, MeetingResponse,
    MeetingStatusUpdate, MeetingUpdateRequest,
)


class MeetingService:
    """Service for meeting lifecycle management."""

    def __init__(self, session: AsyncSession) -> None:
        self.meeting_repo = MeetingRepository(session)

    async def create_meeting(self, data: MeetingCreateRequest, org_id: UUID, user_id: UUID) -> MeetingResponse:
        """Create a new meeting session."""
        meeting = await self.meeting_repo.create(
            title=data.title, description=data.description, platform=data.platform,
            language=data.language, org_id=org_id, created_by=user_id,
        )
        return MeetingResponse.model_validate(meeting)

    async def get_meeting(self, meeting_id: UUID, org_id: UUID) -> MeetingResponse:
        """Get meeting details, scoped to organization."""
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting or meeting.org_id != org_id:
            raise NotFoundException("Meeting", str(meeting_id))
        return MeetingResponse.model_validate(meeting)

    async def list_meetings(self, org_id: UUID, status: Optional[str] = None,
                             offset: int = 0, limit: int = 20) -> tuple[List[MeetingListResponse], int]:
        """List meetings for an organization."""
        meetings, total = await self.meeting_repo.list_by_org(org_id, status=status, offset=offset, limit=limit)
        return [MeetingListResponse.model_validate(m) for m in meetings], total

    async def update_meeting(self, meeting_id: UUID, org_id: UUID, data: MeetingUpdateRequest) -> MeetingResponse:
        """Update meeting details."""
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting or meeting.org_id != org_id:
            raise NotFoundException("Meeting", str(meeting_id))
        updated = await self.meeting_repo.update_by_id(meeting_id, **data.model_dump(exclude_none=True))
        return MeetingResponse.model_validate(updated)

    async def update_status(self, meeting_id: UUID, org_id: UUID, data: MeetingStatusUpdate) -> MeetingResponse:
        """Update meeting lifecycle status with timestamp tracking."""
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting or meeting.org_id != org_id:
            raise NotFoundException("Meeting", str(meeting_id))

        now = datetime.now(timezone.utc)
        kwargs = {"status": data.status}

        if data.status == "recording" and not meeting.started_at:
            kwargs["started_at"] = now
        elif data.status in ("completed", "failed"):
            kwargs["ended_at"] = now
            if meeting.started_at:
                kwargs["duration_seconds"] = int((now - meeting.started_at).total_seconds())

        updated = await self.meeting_repo.update_by_id(meeting_id, **kwargs)
        await set_meeting_status(str(meeting_id), data.status)
        return MeetingResponse.model_validate(updated)

    async def delete_meeting(self, meeting_id: UUID, org_id: UUID) -> bool:
        """Delete a meeting and all associated data."""
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting or meeting.org_id != org_id:
            raise NotFoundException("Meeting", str(meeting_id))
        return await self.meeting_repo.delete_by_id(meeting_id)
