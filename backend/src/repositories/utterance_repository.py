"""
Utterance repository.

Data access layer for utterance (transcript segment) entities.
"""

from typing import List
from uuid import UUID

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.utterance import Utterance
from src.repositories.base import BaseRepository


class UtteranceRepository(BaseRepository[Utterance]):
    """Repository for utterance data access operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Utterance, session)

    async def list_by_meeting(self, meeting_id: UUID) -> List[Utterance]:
        """Get all utterances for a meeting, ordered by sequence."""
        stmt = (
            select(Utterance)
            .where(Utterance.meeting_id == meeting_id)
            .order_by(Utterance.sequence_number.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_latest_sequence(self, meeting_id: UUID) -> int:
        """Get the latest sequence number for a meeting's utterances."""
        from sqlalchemy import func
        stmt = select(func.max(Utterance.sequence_number)).where(Utterance.meeting_id == meeting_id)
        result = await self.session.execute(stmt)
        return result.scalar() or 0

    async def search_text(self, meeting_id: UUID, query: str) -> List[Utterance]:
        """Basic text search within a meeting's utterances."""
        stmt = (
            select(Utterance)
            .where(Utterance.meeting_id == meeting_id)
            .where(
                or_(
                    Utterance.text.ilike(f"%{query}%"),
                    Utterance.raw_text.ilike(f"%{query}%"),
                    Utterance.cleaned_text.ilike(f"%{query}%"),
                )
            )
            .order_by(Utterance.sequence_number.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
