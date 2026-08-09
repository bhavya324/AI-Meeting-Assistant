"""
Users API routes.

Handles user profile retrieval, updates, and organization user listing.
"""

from fastapi import APIRouter, Query

from src.api.deps import CurrentUser, DBSession, AdminUser
from src.schemas.common import PaginatedResponse
from src.schemas.user import UserResponse, UserUpdateRequest, UserRoleUpdateRequest, UserListResponse
from src.services.user_service import UserService

router = APIRouter()


@router.get("/me", response_model=UserResponse)
async def get_current_user_profile(user: CurrentUser, db: DBSession):
    """Get the current authenticated user's profile."""
    service = UserService(db)
    return await service.get_user(user.user_id)


@router.put("/me", response_model=UserResponse)
async def update_current_user(data: UserUpdateRequest, user: CurrentUser, db: DBSession):
    """Update the current user's profile."""
    service = UserService(db)
    return await service.update_user(user.user_id, data)


@router.get("", response_model=PaginatedResponse[UserListResponse])
async def list_users(user: CurrentUser, db: DBSession,
                     page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    """List all users in the current organization."""
    service = UserService(db)
    users, total = await service.list_org_users(user.org_id, offset=(page-1)*page_size, limit=page_size)
    return PaginatedResponse.create(users, total, page, page_size)


@router.put("/{user_id}/role", response_model=UserResponse)
async def update_user_role(user_id: str, data: UserRoleUpdateRequest, admin: AdminUser, db: DBSession):
    """Update a user's role (admin only)."""
    from uuid import UUID
    service = UserService(db)
    return await service.update_role(UUID(user_id), data.role)
