"""
User repository.

Data access layer for user entities with email lookup and org-scoped queries.
"""

from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user import User
from src.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Repository for user data access operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(User, session)

    async def get_by_email(self, email: str) -> Optional[User]:
        """Find a user by email address."""
        stmt = select(User).where(User.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_org(self, org_id: UUID, offset: int = 0, limit: int = 20):
        """List all users in an organization."""
        return await self.list_all(filters={"org_id": org_id}, offset=offset, limit=limit)

    async def update_role(self, user_id: UUID, role: str) -> Optional[User]:
        """Update a user's RBAC role."""
        return await self.update_by_id(user_id, role=role)

    async def deactivate(self, user_id: UUID) -> Optional[User]:
        """Deactivate a user account."""
        return await self.update_by_id(user_id, is_active=False)
