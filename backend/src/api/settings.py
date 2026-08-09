"""
Settings API routes.

Handles user and organization settings retrieval and updates.
"""

from fastapi import APIRouter
from src.api.deps import CurrentUser, DBSession, AdminUser
from src.schemas.settings import (
    UserSettingsResponse, UserSettingsUpdateRequest,
    OrgSettingsResponse, OrgSettingsUpdateRequest,
)
from src.services.settings_service import SettingsService

router = APIRouter()


@router.get("/user", response_model=UserSettingsResponse)
async def get_user_settings(user: CurrentUser, db: DBSession):
    """Get current user settings."""
    service = SettingsService(db)
    return await service.get_user_settings(user.user_id)


@router.put("/user", response_model=UserSettingsResponse)
async def update_user_settings(data: UserSettingsUpdateRequest, user: CurrentUser, db: DBSession):
    """Update current user settings."""
    service = SettingsService(db)
    return await service.update_user_settings(user.user_id, data)


@router.get("/organization", response_model=OrgSettingsResponse)
async def get_org_settings(user: CurrentUser, db: DBSession):
    """Get organization settings."""
    service = SettingsService(db)
    return await service.get_org_settings(user.org_id)


@router.put("/organization", response_model=OrgSettingsResponse)
async def update_org_settings(data: OrgSettingsUpdateRequest, admin: AdminUser, db: DBSession):
    """Update organization settings (admin only)."""
    service = SettingsService(db)
    return await service.update_org_settings(admin.org_id, data)
