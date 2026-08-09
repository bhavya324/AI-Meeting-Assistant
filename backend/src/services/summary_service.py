"""
Summary service.

Handles summary retrieval and triggers background summary generation.
"""

from typing import List
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import NotFoundException
from src.core.config import get_settings
from src.repositories.summary_repository import SummaryRepository
from src.repositories.meeting_repository import MeetingRepository
from src.schemas.summary import SummaryResponse, SummaryGenerateRequest

settings = get_settings()


class SummaryService:
    """Service for meeting summary management."""

    def __init__(self, session: AsyncSession) -> None:
        self.summary_repo = SummaryRepository(session)
        self.meeting_repo = MeetingRepository(session)

    async def get_summary(self, meeting_id: UUID, org_id: UUID, summary_type: str = "executive") -> SummaryResponse:
        """Get the latest summary for a meeting."""
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting or meeting.org_id != org_id:
            raise NotFoundException("Meeting", str(meeting_id))
        summary = await self.summary_repo.get_by_meeting(meeting_id, summary_type)
        if not summary:
            raise NotFoundException("Summary", str(meeting_id))
        return SummaryResponse.model_validate(summary)

    async def list_summaries(self, meeting_id: UUID, org_id: UUID) -> List[SummaryResponse]:
        """List all summary versions for a meeting."""
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting or meeting.org_id != org_id:
            raise NotFoundException("Meeting", str(meeting_id))
        summaries = await self.summary_repo.list_by_meeting(meeting_id)
        return [SummaryResponse.model_validate(s) for s in summaries]

    async def trigger_generation(self, meeting_id: UUID, org_id: UUID, data: SummaryGenerateRequest) -> dict:
        """Enqueue a summary generation background job."""
        from src.core.redis import get_redis
        from arq.connections import ArqRedis
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting or meeting.org_id != org_id:
            raise NotFoundException("Meeting", str(meeting_id))

        redis = get_redis()
        arq_redis = ArqRedis(redis.connection_pool)
        job = await arq_redis.enqueue_job(
            "generate_summary",
            str(meeting_id), str(org_id), data.summary_type, data.force_regenerate,
            _queue_name=settings.arq_queue_name,
        )
        return {"job_id": job.job_id, "status": "queued", "message": "Summary generation started"}
