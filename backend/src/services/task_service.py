"""
Task management service.

Handles task CRUD, status transitions, subtask management, and assignment.
"""

from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.exceptions import NotFoundException
from src.repositories.task_repository import TaskRepository
from src.schemas.task import TaskCreateRequest, TaskResponse, TaskUpdateRequest, TaskListResponse


class TaskService:
    """Service for task management operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.task_repo = TaskRepository(session)

    async def create_task(self, data: TaskCreateRequest, org_id: UUID, user_id: UUID) -> TaskResponse:
        """Create a new task with optional subtasks."""
        task = await self.task_repo.create(
            title=data.title, description=data.description, priority=data.priority,
            due_date=data.due_date, assignee_id=data.assignee_id, org_id=org_id,
            meeting_id=data.meeting_id, created_by_id=user_id, tags=data.tags,
            estimated_hours=data.estimated_hours,
        )
        for i, sub in enumerate(data.subtasks):
            await self.task_repo.create_subtask(task.id, title=sub.title, description=sub.description, sequence_number=i)
        updated = await self.task_repo.get_by_id(task.id)
        return TaskResponse.model_validate(updated)

    async def get_task(self, task_id: UUID) -> TaskResponse:
        """Get task details with subtasks."""
        task = await self.task_repo.get_by_id(task_id)
        if not task:
            raise NotFoundException("Task", str(task_id))
        return TaskResponse.model_validate(task)

    async def list_tasks(self, org_id: UUID, status: Optional[str] = None,
                         assignee_id: Optional[UUID] = None,
                         offset: int = 0, limit: int = 20) -> tuple[List[TaskListResponse], int]:
        """List tasks with optional filters."""
        tasks, total = await self.task_repo.list_by_org(org_id, status, assignee_id, offset, limit)
        return [TaskListResponse.model_validate(t) for t in tasks], total

    async def update_task(self, task_id: UUID, data: TaskUpdateRequest) -> TaskResponse:
        """Update task fields."""
        update_data = data.model_dump(exclude_none=True)
        if data.status == "completed":
            update_data["completed_at"] = datetime.now(timezone.utc)
        task = await self.task_repo.update_by_id(task_id, **update_data)
        if not task:
            raise NotFoundException("Task", str(task_id))
        return TaskResponse.model_validate(task)

    async def delete_task(self, task_id: UUID) -> bool:
        """Delete a task."""
        if not await self.task_repo.exists(task_id):
            raise NotFoundException("Task", str(task_id))
        return await self.task_repo.delete_by_id(task_id)

    async def toggle_subtask(self, subtask_id: UUID) -> dict:
        """Toggle a subtask's completion status."""
        subtask = await self.task_repo.toggle_subtask(subtask_id)
        if not subtask:
            raise NotFoundException("Subtask", str(subtask_id))
        return {"id": str(subtask.id), "is_completed": subtask.is_completed}
