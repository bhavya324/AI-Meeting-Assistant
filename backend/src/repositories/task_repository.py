"""
Task repository.

Data access layer for tasks with status filtering and assignee queries.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.task import Task
from src.models.subtask import Subtask
from src.repositories.base import BaseRepository


class TaskRepository(BaseRepository[Task]):
    """Repository for task data access operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Task, session)

    async def list_by_org(self, org_id: UUID, status: Optional[str] = None,
                          assignee_id: Optional[UUID] = None,
                          offset: int = 0, limit: int = 20):
        """List tasks for an organization with optional filters."""
        filters = {"org_id": org_id}
        if status:
            filters["status"] = status
        if assignee_id:
            filters["assignee_id"] = assignee_id
        return await self.list_all(filters=filters, offset=offset, limit=limit)

    async def list_by_assignee(self, assignee_id: UUID, offset: int = 0, limit: int = 20):
        """List tasks assigned to a specific user."""
        return await self.list_all(filters={"assignee_id": assignee_id}, offset=offset, limit=limit)

    async def create_subtask(self, task_id: UUID, **kwargs) -> Subtask:
        """Add a subtask to a task."""
        subtask = Subtask(task_id=task_id, **kwargs)
        self.session.add(subtask)
        await self.session.flush()
        await self.session.refresh(subtask)
        return subtask

    async def toggle_subtask(self, subtask_id: UUID) -> Optional[Subtask]:
        """Toggle subtask completion status."""
        stmt = select(Subtask).where(Subtask.id == subtask_id)
        result = await self.session.execute(stmt)
        subtask = result.scalar_one_or_none()
        if subtask:
            subtask.is_completed = not subtask.is_completed
            await self.session.flush()
            await self.session.refresh(subtask)
        return subtask
