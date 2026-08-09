"""
FastAPI dependency injection module.

Provides common dependencies for database sessions, authenticated users,
and service instantiation across all API routes.
"""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db_session
from src.core.security import TokenPayload, get_current_user, require_role, UserRole

DBSession = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUser = Annotated[TokenPayload, Depends(get_current_user)]
AdminUser = Annotated[TokenPayload, Depends(require_role(UserRole.ADMIN))]
OrganiserUser = Annotated[TokenPayload, Depends(require_role(UserRole.ORGANISER))]
MemberUser = Annotated[TokenPayload, Depends(require_role(UserRole.MEMBER))]


def get_client_ip(request: Request) -> str:
    """Extract client IP from request, considering proxy headers."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def get_user_agent(request: Request) -> str:
    """Extract User-Agent header."""
    return request.headers.get("User-Agent", "")
