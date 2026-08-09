"""
Meeting repository.

Data access layer for meeting entities with status filtering and org-scoped queries.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.meeting import Meeting
from src.repositories.base import BaseRepository


class MeetingRepository(BaseRepository[Meeting]):
    """Repository for meeting data access operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Meeting, session)

    async def list_by_org(self, org_id: UUID, status: Optional[str] = None,
                          offset: int = 0, limit: int = 20):
        """List meetings for an organization, optionally filtered by status."""
        filters = {"org_id": org_id}
        if status:
            filters["status"] = status
        return await self.list_all(filters=filters, offset=offset, limit=limit)

    async def update_status(self, meeting_id: UUID, status: str) -> Optional[Meeting]:
        """Update meeting lifecycle status."""
        return await self.update_by_id(meeting_id, status=status)

    async def list_by_user(self, user_id: UUID, offset: int = 0, limit: int = 20):
        """List meetings created by a specific user."""
        return await self.list_all(filters={"created_by": user_id}, offset=offset, limit=limit)
