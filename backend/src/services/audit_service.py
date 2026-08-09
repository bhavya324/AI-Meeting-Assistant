"""
Audit service.

Handles audit log creation and querying for compliance reporting.
"""

from typing import List
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from src.repositories.audit_log_repository import AuditLogRepository


class AuditService:
    """Service for audit log operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.audit_repo = AuditLogRepository(session)

    async def log(self, user_id: UUID = None, org_id: UUID = None, action: str = "",
                  resource_type: str = None, resource_id: str = None,
                  details_json: str = None, ip_address: str = None, user_agent: str = None):
        """Create an audit log entry."""
        return await self.audit_repo.log_action(
            user_id=user_id, org_id=org_id, action=action,
            resource_type=resource_type, resource_id=resource_id,
            details_json=details_json, ip_address=ip_address, user_agent=user_agent,
        )

    async def list_by_org(self, org_id: UUID, action: str = None, offset: int = 0, limit: int = 50):
        """List audit logs for an organization."""
        return await self.audit_repo.list_by_org(org_id, action=action, offset=offset, limit=limit)
