"""
Meetings API routes.

Handles meeting CRUD, status updates, and listing.
"""

from uuid import UUID
from fastapi import APIRouter, Query

from src.api.deps import CurrentUser, DBSession
from src.schemas.common import PaginatedResponse, MessageResponse
from src.schemas.meeting import (
    MeetingCreateRequest, MeetingListResponse, MeetingResponse,
    MeetingStatusUpdate, MeetingUpdateRequest,
)
from src.services.meeting_service import MeetingService

router = APIRouter()


@router.post("", response_model=MeetingResponse, status_code=201)
async def create_meeting(data: MeetingCreateRequest, user: CurrentUser, db: DBSession):
    """Create a new meeting session."""
    service = MeetingService(db)
    return await service.create_meeting(data, user.org_id, user.user_id)


@router.get("", response_model=PaginatedResponse[MeetingListResponse])
async def list_meetings(user: CurrentUser, db: DBSession,
                        status: str = Query(None), page: int = Query(1, ge=1),
                        page_size: int = Query(20, ge=1, le=100)):
    """List meetings for the current organization."""
    service = MeetingService(db)
    meetings, total = await service.list_meetings(user.org_id, status, (page-1)*page_size, page_size)
    return PaginatedResponse.create(meetings, total, page, page_size)


@router.get("/{meeting_id}", response_model=MeetingResponse)
async def get_meeting(meeting_id: UUID, user: CurrentUser, db: DBSession):
    """Get meeting details."""
    service = MeetingService(db)
    return await service.get_meeting(meeting_id, user.org_id)


@router.put("/{meeting_id}", response_model=MeetingResponse)
async def update_meeting(meeting_id: UUID, data: MeetingUpdateRequest, user: CurrentUser, db: DBSession):
    """Update meeting details."""
    service = MeetingService(db)
    return await service.update_meeting(meeting_id, user.org_id, data)


@router.put("/{meeting_id}/status", response_model=MeetingResponse)
async def update_meeting_status(meeting_id: UUID, data: MeetingStatusUpdate, user: CurrentUser, db: DBSession):
    """Update meeting lifecycle status."""
    service = MeetingService(db)
    return await service.update_status(meeting_id, user.org_id, data)


@router.delete("/{meeting_id}", response_model=MessageResponse)
async def delete_meeting(meeting_id: UUID, user: CurrentUser, db: DBSession):
    """Delete a meeting and all associated data."""
    service = MeetingService(db)
    await service.delete_meeting(meeting_id, user.org_id)
    return MessageResponse(message="Meeting deleted successfully")
