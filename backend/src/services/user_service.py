"""
User management service.

Handles user CRUD operations, role management, and profile updates.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import NotFoundException
from src.repositories.user_repository import UserRepository
from src.schemas.user import UserResponse, UserUpdateRequest, UserListResponse


class UserService:
    """Service for user profile and management operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.user_repo = UserRepository(session)

    async def get_user(self, user_id: UUID) -> UserResponse:
        """Get a user by ID."""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundException("User", str(user_id))
        return UserResponse.model_validate(user)

    async def update_user(self, user_id: UUID, data: UserUpdateRequest) -> UserResponse:
        """Update a user's profile."""
        user = await self.user_repo.update_by_id(user_id, **data.model_dump(exclude_none=True))
        if not user:
            raise NotFoundException("User", str(user_id))
        return UserResponse.model_validate(user)

    async def list_org_users(self, org_id: UUID, offset: int = 0, limit: int = 20) -> tuple[List[UserListResponse], int]:
        """List all users in an organization."""
        users, total = await self.user_repo.list_by_org(org_id, offset=offset, limit=limit)
        return [UserListResponse.model_validate(u) for u in users], total

    async def update_role(self, user_id: UUID, role: str) -> UserResponse:
        """Update a user's RBAC role (admin only)."""
        user = await self.user_repo.update_role(user_id, role)
        if not user:
            raise NotFoundException("User", str(user_id))
        return UserResponse.model_validate(user)

    async def deactivate_user(self, user_id: UUID) -> UserResponse:
        """Deactivate a user account."""
        user = await self.user_repo.deactivate(user_id)
        if not user:
            raise NotFoundException("User", str(user_id))
        return UserResponse.model_validate(user)
