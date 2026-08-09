"""
Transcript service.

Handles transcript retrieval, search, and speaker map management.
"""

from typing import List
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import NotFoundException
from src.repositories.utterance_repository import UtteranceRepository
from src.repositories.meeting_repository import MeetingRepository
from src.schemas.utterance import UtteranceResponse, TranscriptSearchRequest, TranscriptSearchResult


class TranscriptService:
    """Service for transcript viewing and search operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.utterance_repo = UtteranceRepository(session)
        self.meeting_repo = MeetingRepository(session)

    async def get_transcript(self, meeting_id: UUID, org_id: UUID) -> List[UtteranceResponse]:
        """Get the full transcript for a meeting, ordered by time."""
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting or meeting.org_id != org_id:
            raise NotFoundException("Meeting", str(meeting_id))
        utterances = await self.utterance_repo.list_by_meeting(meeting_id)
        return [UtteranceResponse.model_validate(u) for u in utterances]

    async def search_transcript(self, meeting_id: UUID, query: str, org_id: UUID) -> List[UtteranceResponse]:
        """Search within a meeting's transcript text."""
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting or meeting.org_id != org_id:
            raise NotFoundException("Meeting", str(meeting_id))
        results = await self.utterance_repo.search_text(meeting_id, query)
        return [UtteranceResponse.model_validate(u) for u in results]
