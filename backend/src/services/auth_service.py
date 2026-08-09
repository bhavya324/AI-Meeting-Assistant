"""
Authentication service.

Handles user registration, login, token refresh, and logout.
Orchestrates between user repository and JWT token management.
"""

import json
import re
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import AlreadyExistsException, AuthenticationException
from src.core.security import (
    create_access_token, create_refresh_token, decode_token,
    hash_password, verify_password,
)
from src.core.config import get_settings
from src.core.redis import cache_delete, cache_set
from src.repositories.organization_repository import OrganizationRepository
from src.repositories.user_repository import UserRepository
from src.repositories.audit_log_repository import AuditLogRepository
from src.schemas.auth import AuthUserResponse, LoginRequest, RegisterRequest, TokenResponse

settings = get_settings()


class AuthService:
    """Service for authentication and token management."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)
        self.org_repo = OrganizationRepository(session)
        self.audit_repo = AuditLogRepository(session)

    async def register(self, data: RegisterRequest, ip_address: str = None) -> tuple[AuthUserResponse, TokenResponse]:
        """Register a new user, creating an organization if needed."""
        existing = await self.user_repo.get_by_email(data.email)
        if existing:
            raise AlreadyExistsException("User", "email", data.email)

        # Create or find organization
        org = None
        if data.org_slug:
            org = await self.org_repo.get_by_slug(data.org_slug)
        if not org:
            slug = data.org_slug or re.sub(r"[^a-z0-9]+", "-", data.org_name.lower() if data.org_name else data.full_name.lower()).strip("-")
            org = await self.org_repo.create(
                name=data.org_name or data.full_name + "'s Organization",
                slug=slug,
            )

        # In development, auto-verify users so email verification isn't required
        auto_verified = settings.app_env == "development"

        # Create user
        user = await self.user_repo.create(
            email=data.email,
            hashed_password=hash_password(data.password),
            full_name=data.full_name,
            org_id=org.id,
            role="admin" if not data.org_slug else "member",
            is_verified=auto_verified,
        )

        # Generate tokens
        tokens = self._create_tokens(user.id, org.id, user.role)

        # Audit log
        await self.audit_repo.log_action(
            user_id=user.id, org_id=org.id, action="register",
            resource_type="user", resource_id=str(user.id), ip_address=ip_address,
        )

        user_response = AuthUserResponse(
            id=user.id, email=user.email, full_name=user.full_name,
            role=user.role, org_id=org.id, org_name=org.name,
            is_verified=user.is_verified,
        )
        return user_response, tokens

    async def login(self, data: LoginRequest, ip_address: str = None, user_agent: str = None) -> tuple[AuthUserResponse, TokenResponse]:
        """Authenticate a user and return tokens."""
        user = await self.user_repo.get_by_email(data.email)
        if not user or not verify_password(data.password, user.hashed_password):
            raise AuthenticationException("Invalid email or password")
        if not user.is_active:
            raise AuthenticationException("Account is deactivated")

        org = await self.org_repo.get_by_id(user.org_id)
        tokens = self._create_tokens(user.id, user.org_id, user.role)

        # Cache session
        await cache_set(f"session:{user.id}", {"org_id": str(user.org_id), "role": user.role}, ttl=3600)

        # Audit log
        await self.audit_repo.log_action(
            user_id=user.id, org_id=user.org_id, action="login",
            resource_type="user", resource_id=str(user.id),
            ip_address=ip_address, user_agent=user_agent,
        )

        user_response = AuthUserResponse(
            id=user.id, email=user.email, full_name=user.full_name,
            role=user.role, org_id=user.org_id, org_name=org.name if org else "",
            avatar_url=user.avatar_url, is_verified=user.is_verified,
        )
        return user_response, tokens

    async def refresh(self, refresh_token: str) -> TokenResponse:
        """Generate new token pair from a valid refresh token."""
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise AuthenticationException("Invalid refresh token")
        user_id = UUID(payload["sub"])
        org_id = UUID(payload["org_id"])
        role = payload["role"]
        return self._create_tokens(user_id, org_id, role)

    async def logout(self, user_id: UUID) -> None:
        """Invalidate user session cache."""
        await cache_delete(f"session:{user_id}")

    def _create_tokens(self, user_id: UUID, org_id: UUID, role: str) -> TokenResponse:
        """Generate access and refresh token pair."""
        access = create_access_token(user_id, org_id, role)
        refresh = create_refresh_token(user_id, org_id, role)
        return TokenResponse(
            access_token=access, refresh_token=refresh,
            expires_in=settings.access_token_expire_minutes * 60,
        )
