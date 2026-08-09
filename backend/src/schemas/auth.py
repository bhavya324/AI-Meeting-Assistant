"""
Authentication schemas.

Request and response models for login, registration, token refresh, and logout.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from src.schemas.common import SaarBaseSchema


class LoginRequest(BaseModel):
    """Login credentials."""
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class RegisterRequest(BaseModel):
    """New user registration data."""
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    org_name: Optional[str] = Field(default=None, max_length=255)
    org_slug: Optional[str] = Field(default=None, max_length=255)


class TokenResponse(BaseModel):
    """JWT token pair response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshTokenRequest(BaseModel):
    """Token refresh request."""
    refresh_token: str


class AuthUserResponse(SaarBaseSchema):
    """Authenticated user info returned after login."""
    id: UUID
    email: str
    full_name: str
    role: str
    org_id: UUID
    org_name: str
    avatar_url: Optional[str] = None
    is_verified: bool
