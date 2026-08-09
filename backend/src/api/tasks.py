"""
Tasks API routes.

Handles task CRUD, subtask toggling, and filtered listing.
"""

from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Query
from src.api.deps import CurrentUser, DBSession
from src.schemas.common import PaginatedResponse, MessageResponse
from src.schemas.task import TaskCreateRequest, TaskResponse, TaskUpdateRequest, TaskListResponse
from src.services.task_service import TaskService

router = APIRouter()


@router.post("", response_model=TaskResponse, status_code=201)
async def create_task(data: TaskCreateRequest, user: CurrentUser, db: DBSession):
    """Create a new task."""
    service = TaskService(db)
    return await service.create_task(data, user.org_id, user.user_id)


@router.get("", response_model=PaginatedResponse[TaskListResponse])
async def list_tasks(user: CurrentUser, db: DBSession,
                     status: Optional[str] = Query(None),
                     assignee_id: Optional[UUID] = Query(None),
                     page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    """List tasks with optional filters."""
    service = TaskService(db)
    tasks, total = await service.list_tasks(user.org_id, status, assignee_id, (page-1)*page_size, page_size)
    return PaginatedResponse.create(tasks, total, page, page_size)


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: UUID, user: CurrentUser, db: DBSession):
    """Get task details with subtasks."""
    service = TaskService(db)
    return await service.get_task(task_id)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: UUID, data: TaskUpdateRequest, user: CurrentUser, db: DBSession):
    """Update task fields."""
    service = TaskService(db)
    return await service.update_task(task_id, data)


@router.delete("/{task_id}", response_model=MessageResponse)
async def delete_task(task_id: UUID, user: CurrentUser, db: DBSession):
    """Delete a task."""
    service = TaskService(db)
    await service.delete_task(task_id)
    return MessageResponse(message="Task deleted successfully")


@router.post("/{task_id}/subtasks/{subtask_id}/toggle")
async def toggle_subtask(task_id: UUID, subtask_id: UUID, user: CurrentUser, db: DBSession):
    """Toggle a subtask's completion status."""
    service = TaskService(db)
    return await service.toggle_subtask(subtask_id)
