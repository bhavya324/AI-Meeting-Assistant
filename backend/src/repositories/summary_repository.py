"""
Summary repository.

Data access layer for meeting summaries.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.summary import MeetingSummary
from src.repositories.base import BaseRepository


class SummaryRepository(BaseRepository[MeetingSummary]):
    """Repository for meeting summary data access operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(MeetingSummary, session)

    async def get_by_meeting(self, meeting_id: UUID, summary_type: str = "executive") -> Optional[MeetingSummary]:
        """Get the latest summary for a meeting by type."""
        stmt = (
            select(MeetingSummary)
            .where(MeetingSummary.meeting_id == meeting_id)
            .where(MeetingSummary.summary_type == summary_type)
            .order_by(MeetingSummary.version.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_meeting(self, meeting_id: UUID) -> List[MeetingSummary]:
        """Get all summaries for a meeting."""
        stmt = (
            select(MeetingSummary)
            .where(MeetingSummary.meeting_id == meeting_id)
            .order_by(MeetingSummary.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
