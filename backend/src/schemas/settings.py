"""
Settings schemas.

Request and response models for user and organization settings.
"""

from typing import Optional
from uuid import UUID

from pydantic import BaseModel

from src.schemas.common import SaarBaseSchema


class UserSettingsResponse(SaarBaseSchema):
    """User preference settings."""
    user_id: UUID
    theme: str = "dark"
    language: str = "en"
    notifications_enabled: bool = True
    email_notifications: bool = True
    auto_record: bool = False
    default_platform: str = "google_meet"


class UserSettingsUpdateRequest(BaseModel):
    """Update user preferences."""
    theme: Optional[str] = None
    language: Optional[str] = None
    notifications_enabled: Optional[bool] = None
    email_notifications: Optional[bool] = None
    auto_record: Optional[bool] = None
    default_platform: Optional[str] = None


class OrgSettingsResponse(SaarBaseSchema):
    """Organization-level settings."""
    org_id: UUID
    default_language: str = "hi-en"
    max_meeting_duration_hours: int = 4
    auto_summarize: bool = True
    auto_extract_actions: bool = True
    knowledge_base_enabled: bool = True


class OrgSettingsUpdateRequest(BaseModel):
    """Update organization settings."""
    default_language: Optional[str] = None
    max_meeting_duration_hours: Optional[int] = None
    auto_summarize: Optional[bool] = None
    auto_extract_actions: Optional[bool] = None
    knowledge_base_enabled: Optional[bool] = None
