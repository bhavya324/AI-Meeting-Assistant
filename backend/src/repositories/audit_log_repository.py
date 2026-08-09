"""
Audit log repository.

Data access layer for immutable audit log entries.
"""

from typing import List
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.audit_log import AuditLog
from src.repositories.base import BaseRepository


class AuditLogRepository(BaseRepository[AuditLog]):
    """Repository for audit log data access operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(AuditLog, session)

    async def list_by_org(self, org_id: UUID, action: str = None,
                          offset: int = 0, limit: int = 50):
        """List audit logs for an organization, optionally by action type."""
        filters = {"org_id": org_id}
        if action:
            filters["action"] = action
        return await self.list_all(filters=filters, offset=offset, limit=limit)

    async def list_by_user(self, user_id: UUID, offset: int = 0, limit: int = 50):
        """List audit logs for a specific user."""
        return await self.list_all(filters={"user_id": user_id}, offset=offset, limit=limit)

    async def log_action(self, user_id: UUID = None, org_id: UUID = None,
                         action: str = "", resource_type: str = None,
                         resource_id: str = None, details_json: str = None,
                         ip_address: str = None, user_agent: str = None) -> AuditLog:
        """Create an immutable audit log entry."""
        return await self.create(
            user_id=user_id, org_id=org_id, action=action,
            resource_type=resource_type, resource_id=resource_id,
            details_json=details_json, ip_address=ip_address, user_agent=user_agent,
        )
