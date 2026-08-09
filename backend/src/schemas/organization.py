"""
Organization schemas.

Request and response models for organization management.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from src.schemas.common import SaarBaseSchema


class OrganizationResponse(SaarBaseSchema):
    """Organization details response."""
    id: UUID
    name: str
    slug: str
    description: Optional[str] = None
    logo_url: Optional[str] = None
    is_active: bool
    created_at: datetime


class OrganizationUpdateRequest(BaseModel):
    """Organization update fields."""
    name: Optional[str] = Field(default=None, max_length=255)
    description: Optional[str] = None
    logo_url: Optional[str] = Field(default=None, max_length=512)
