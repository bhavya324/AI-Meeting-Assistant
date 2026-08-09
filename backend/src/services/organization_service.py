"""
Organization management service.

Handles organization CRUD and settings management.
"""

from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import NotFoundException
from src.repositories.organization_repository import OrganizationRepository
from src.schemas.organization import OrganizationResponse, OrganizationUpdateRequest


class OrganizationService:
    """Service for organization management operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.org_repo = OrganizationRepository(session)

    async def get_organization(self, org_id: UUID) -> OrganizationResponse:
        """Get organization details."""
        org = await self.org_repo.get_by_id(org_id)
        if not org:
            raise NotFoundException("Organization", str(org_id))
        return OrganizationResponse.model_validate(org)

    async def update_organization(self, org_id: UUID, data: OrganizationUpdateRequest) -> OrganizationResponse:
        """Update organization details."""
        org = await self.org_repo.update_by_id(org_id, **data.model_dump(exclude_none=True))
        if not org:
            raise NotFoundException("Organization", str(org_id))
        return OrganizationResponse.model_validate(org)
