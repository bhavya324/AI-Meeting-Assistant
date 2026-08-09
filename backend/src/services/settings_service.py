"""
Settings service.

Handles user and organization settings stored as JSON preferences.
"""

import json
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from src.core.exceptions import NotFoundException
from src.repositories.user_repository import UserRepository
from src.repositories.organization_repository import OrganizationRepository
from src.schemas.settings import (
    UserSettingsResponse, UserSettingsUpdateRequest,
    OrgSettingsResponse, OrgSettingsUpdateRequest,
)

DEFAULT_USER_SETTINGS = {
    "theme": "dark", "language": "en", "notifications_enabled": True,
    "email_notifications": True, "auto_record": False, "default_platform": "google_meet",
}
DEFAULT_ORG_SETTINGS = {
    "default_language": "hi-en", "max_meeting_duration_hours": 4,
    "auto_summarize": True, "auto_extract_actions": True, "knowledge_base_enabled": True,
}


class SettingsService:
    """Service for user and organization settings management."""

    def __init__(self, session: AsyncSession) -> None:
        self.user_repo = UserRepository(session)
        self.org_repo = OrganizationRepository(session)

    async def get_user_settings(self, user_id: UUID) -> UserSettingsResponse:
        """Get user preferences, falling back to defaults."""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundException("User", str(user_id))
        prefs = json.loads(user.preferences_json) if user.preferences_json else {}
        merged = {**DEFAULT_USER_SETTINGS, **prefs}
        return UserSettingsResponse(user_id=user_id, **merged)

    async def update_user_settings(self, user_id: UUID, data: UserSettingsUpdateRequest) -> UserSettingsResponse:
        """Update user preferences."""
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise NotFoundException("User", str(user_id))
        current = json.loads(user.preferences_json) if user.preferences_json else {}
        updated = {**current, **data.model_dump(exclude_none=True)}
        await self.user_repo.update_by_id(user_id, preferences_json=json.dumps(updated))
        merged = {**DEFAULT_USER_SETTINGS, **updated}
        return UserSettingsResponse(user_id=user_id, **merged)

    async def get_org_settings(self, org_id: UUID) -> OrgSettingsResponse:
        """Get organization settings, falling back to defaults."""
        org = await self.org_repo.get_by_id(org_id)
        if not org:
            raise NotFoundException("Organization", str(org_id))
        settings = json.loads(org.settings_json) if org.settings_json else {}
        merged = {**DEFAULT_ORG_SETTINGS, **settings}
        return OrgSettingsResponse(org_id=org_id, **merged)

    async def update_org_settings(self, org_id: UUID, data: OrgSettingsUpdateRequest) -> OrgSettingsResponse:
        """Update organization settings."""
        org = await self.org_repo.get_by_id(org_id)
        if not org:
            raise NotFoundException("Organization", str(org_id))
        current = json.loads(org.settings_json) if org.settings_json else {}
        updated = {**current, **data.model_dump(exclude_none=True)}
        await self.org_repo.update_by_id(org_id, settings_json=json.dumps(updated))
        merged = {**DEFAULT_ORG_SETTINGS, **updated}
        return OrgSettingsResponse(org_id=org_id, **merged)
