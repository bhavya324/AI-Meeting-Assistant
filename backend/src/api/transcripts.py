"""
Transcript API routes.

Handles transcript retrieval and search for meetings.
"""

from typing import List
from uuid import UUID
from fastapi import APIRouter, Query
from src.api.deps import CurrentUser, DBSession
from src.schemas.utterance import UtteranceResponse
from src.services.transcript_service import TranscriptService

router = APIRouter()


@router.get("/{meeting_id}/transcripts", response_model=List[UtteranceResponse])
async def get_transcript(meeting_id: UUID, user: CurrentUser, db: DBSession):
    """Get the full transcript for a meeting."""
    service = TranscriptService(db)
    return await service.get_transcript(meeting_id, user.org_id)


@router.get("/{meeting_id}/transcripts/search", response_model=List[UtteranceResponse])
async def search_transcript(meeting_id: UUID, q: str = Query(..., min_length=1),
                             user: CurrentUser = None, db: DBSession = None):
    """Search within a meeting's transcript."""
    service = TranscriptService(db)
    return await service.search_transcript(meeting_id, q, user.org_id)
