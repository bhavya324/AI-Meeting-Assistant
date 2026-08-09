"""
User schemas.

Request and response models for user profile management.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from src.schemas.common import SaarBaseSchema


class UserResponse(SaarBaseSchema):
    """User profile response."""
    id: UUID
    email: str
    full_name: str
    avatar_url: Optional[str] = None
    role: str
    is_active: bool
    is_verified: bool
    org_id: UUID
    created_at: datetime


class UserUpdateRequest(BaseModel):
    """User profile update."""
    full_name: Optional[str] = Field(default=None, max_length=255)
    avatar_url: Optional[str] = Field(default=None, max_length=512)


class UserRoleUpdateRequest(BaseModel):
    """Admin role update for a user."""
    role: str = Field(pattern="^(admin|organiser|member|viewer)$")


class UserListResponse(SaarBaseSchema):
    """Minimal user info for lists and dropdowns."""
    id: UUID
    email: str
    full_name: str
    role: str
    is_active: bool
