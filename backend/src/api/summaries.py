"""
Summary API routes.

Handles summary retrieval and generation triggers for meetings.
"""

from typing import List
from uuid import UUID
from fastapi import APIRouter
from src.api.deps import CurrentUser, DBSession
from src.schemas.summary import SummaryResponse, SummaryGenerateRequest
from src.services.summary_service import SummaryService

router = APIRouter()


@router.get("/{meeting_id}/summaries", response_model=List[SummaryResponse])
async def list_summaries(meeting_id: UUID, user: CurrentUser, db: DBSession):
    """List all summaries for a meeting."""
    service = SummaryService(db)
    return await service.list_summaries(meeting_id, user.org_id)


@router.get("/{meeting_id}/summary", response_model=SummaryResponse)
async def get_summary(meeting_id: UUID, user: CurrentUser, db: DBSession):
    """Get the latest executive summary for a meeting."""
    service = SummaryService(db)
    return await service.get_summary(meeting_id, user.org_id)


@router.post("/{meeting_id}/summaries/generate")
async def generate_summary(meeting_id: UUID, data: SummaryGenerateRequest,
                           user: CurrentUser, db: DBSession):
    """Trigger summary generation for a meeting."""
    service = SummaryService(db)
    return await service.trigger_generation(meeting_id, user.org_id, data)
