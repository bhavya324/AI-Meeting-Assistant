"""
Action item service.

Handles action item CRUD, approval workflow, and task creation.
"""

from typing import Any, Dict, List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.exceptions import NotFoundException
from src.core.config import get_settings
from src.core.redis import get_redis
from src.repositories.action_item_repository import ActionItemRepository
from src.repositories.meeting_repository import MeetingRepository
from src.repositories.task_repository import TaskRepository
from src.repositories.audit_log_repository import AuditLogRepository
from src.schemas.action_item import (
    ActionItemApproveRequest, ActionItemResponse, ActionItemUpdateRequest,
    ActionItemBulkApproveRequest,
)


class ActionItemService:
    """Service for action item review and approval workflow."""

    def __init__(self, session: AsyncSession) -> None:
        self.action_repo = ActionItemRepository(session)
        self.meeting_repo = MeetingRepository(session)
        self.task_repo = TaskRepository(session)
        self.audit_repo = AuditLogRepository(session)

    async def list_by_meeting(self, meeting_id: UUID, org_id: UUID) -> List[ActionItemResponse]:
        """List all action items for a meeting."""
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting or meeting.org_id != org_id:
            raise NotFoundException("Meeting", str(meeting_id))
        items = await self.action_repo.list_by_meeting(meeting_id)
        return [ActionItemResponse.model_validate(i) for i in items]

    async def extract_again(self, meeting_id: UUID, org_id: UUID) -> Dict[str, Any]:
        """Queue action-item extraction again for a completed meeting."""
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting or meeting.org_id != org_id:
            raise NotFoundException("Meeting", str(meeting_id))

        deleted_count = await self.action_repo.delete_unreviewed_by_meeting(meeting_id)
        await self.action_repo.session.commit()

        from arq.connections import ArqRedis

        settings = get_settings()
        redis = get_redis()
        arq_redis = ArqRedis(redis.connection_pool)
        job = await arq_redis.enqueue_job(
            "extract_action_items",
            str(meeting_id),
            str(org_id),
            _queue_name=settings.arq_queue_name,
        )
        return {
            "meeting_id": str(meeting_id),
            "queued": job is not None,
            "job_id": job.job_id if job else None,
            "deleted_unreviewed": deleted_count,
        }

    async def update_item(self, item_id: UUID, data: ActionItemUpdateRequest) -> ActionItemResponse:
        """Update an action item during review."""
        item = await self.action_repo.update_by_id(item_id, **data.model_dump(exclude_none=True))
        if not item:
            raise NotFoundException("ActionItem", str(item_id))
        return ActionItemResponse.model_validate(item)

    async def approve_item(self, item_id: UUID, user_id: UUID, org_id: UUID,
                           data: ActionItemApproveRequest) -> ActionItemResponse:
        """Approve or reject an action item, optionally creating a task."""
        if data.is_approved:
            item = await self.action_repo.approve(item_id, user_id)
        else:
            item = await self.action_repo.reject(item_id, user_id)
        if not item:
            raise NotFoundException("ActionItem", str(item_id))

        if data.is_approved and data.create_task:
            task = await self.task_repo.create(
                title=item.content[:500], description=item.content,
                priority=item.priority, due_date=item.due_date,
                assignee_id=item.assignee_id, org_id=org_id,
                meeting_id=item.meeting_id, created_by_id=user_id,
            )
            await self.action_repo.link_task(item_id, task.id)
            item = await self.action_repo.get_by_id(item_id)

        action = "task_approve" if data.is_approved else "task_reject"
        await self.audit_repo.log_action(
            user_id=user_id, org_id=org_id, action=action,
            resource_type="action_item", resource_id=str(item_id),
        )
        return ActionItemResponse.model_validate(item)

    async def bulk_approve(self, user_id: UUID, org_id: UUID,
                           data: ActionItemBulkApproveRequest) -> List[ActionItemResponse]:
        """Bulk approve/reject multiple action items."""
        results = []
        for item_id in data.action_item_ids:
            req = ActionItemApproveRequest(is_approved=data.is_approved, create_task=data.create_tasks)
            result = await self.approve_item(item_id, user_id, org_id, req)
            results.append(result)
        return results

    async def list_pending(self, org_id: UUID) -> List[ActionItemResponse]:
        """List all pending review action items."""
        items = await self.action_repo.list_pending_review(org_id)
        return [ActionItemResponse.model_validate(i) for i in items]
