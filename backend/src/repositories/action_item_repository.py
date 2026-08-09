"""
Action item repository.

Data access layer for action items with approval workflow queries.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.action_item import ActionItem
from src.repositories.base import BaseRepository


class ActionItemRepository(BaseRepository[ActionItem]):
    """Repository for action item data access operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ActionItem, session)

    async def list_by_meeting(self, meeting_id: UUID) -> List[ActionItem]:
        """Get all action items for a meeting, ordered by sequence."""
        stmt = (
            select(ActionItem)
            .where(ActionItem.meeting_id == meeting_id)
            .order_by(ActionItem.sequence_number.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_pending_review(self, org_id: UUID) -> List[ActionItem]:
        """Get all action items pending review across an org's meetings."""
        from src.models.meeting import Meeting
        stmt = (
            select(ActionItem)
            .join(Meeting, ActionItem.meeting_id == Meeting.id)
            .where(Meeting.org_id == org_id)
            .where(ActionItem.status == "extracted")
            .order_by(ActionItem.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def delete_unreviewed_by_meeting(self, meeting_id: UUID) -> int:
        """Delete extracted action items that have not gone through review."""
        stmt = (
            delete(ActionItem)
            .where(ActionItem.meeting_id == meeting_id)
            .where(ActionItem.status == "extracted")
        )
        result = await self.session.execute(stmt)
        return result.rowcount or 0

    async def approve(self, action_item_id: UUID, reviewed_by: UUID) -> Optional[ActionItem]:
        """Mark an action item as approved."""
        return await self.update_by_id(
            action_item_id, status="approved", is_approved=True, reviewed_by=reviewed_by
        )

    async def reject(self, action_item_id: UUID, reviewed_by: UUID) -> Optional[ActionItem]:
        """Mark an action item as rejected."""
        return await self.update_by_id(
            action_item_id, status="rejected", is_approved=False, reviewed_by=reviewed_by
        )

    async def link_task(self, action_item_id: UUID, task_id: UUID) -> Optional[ActionItem]:
        """Link an approved action item to a created task."""
        return await self.update_by_id(action_item_id, task_id=task_id, status="task_created")
