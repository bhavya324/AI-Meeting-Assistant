"""
Action items API routes.

Handles action item listing, review, and approval workflow.
"""

from typing import Any, Dict, List
from uuid import UUID
from fastapi import APIRouter
from src.api.deps import CurrentUser, DBSession
from src.schemas.action_item import (
    ActionItemResponse, ActionItemUpdateRequest,
    ActionItemApproveRequest, ActionItemBulkApproveRequest,
)
from src.services.action_item_service import ActionItemService

router = APIRouter()


@router.get("/{meeting_id}/action-items", response_model=List[ActionItemResponse])
async def list_action_items(meeting_id: UUID, user: CurrentUser, db: DBSession):
    """List all action items for a meeting."""
    service = ActionItemService(db)
    return await service.list_by_meeting(meeting_id, user.org_id)


@router.post("/{meeting_id}/action-items/extract", response_model=Dict[str, Any])
async def extract_action_items_again(meeting_id: UUID, user: CurrentUser, db: DBSession):
    """Queue action-item extraction again for a meeting."""
    service = ActionItemService(db)
    return await service.extract_again(meeting_id, user.org_id)


@router.put("/action-items/{item_id}", response_model=ActionItemResponse)
async def update_action_item(item_id: UUID, data: ActionItemUpdateRequest,
                             user: CurrentUser, db: DBSession):
    """Update an action item during review."""
    service = ActionItemService(db)
    return await service.update_item(item_id, data)


@router.post("/action-items/{item_id}/approve", response_model=ActionItemResponse)
async def approve_action_item(item_id: UUID, data: ActionItemApproveRequest,
                              user: CurrentUser, db: DBSession):
    """Approve or reject an action item."""
    service = ActionItemService(db)
    return await service.approve_item(item_id, user.user_id, user.org_id, data)


@router.post("/action-items/bulk-approve", response_model=List[ActionItemResponse])
async def bulk_approve(data: ActionItemBulkApproveRequest, user: CurrentUser, db: DBSession):
    """Bulk approve/reject action items."""
    service = ActionItemService(db)
    return await service.bulk_approve(user.user_id, user.org_id, data)
