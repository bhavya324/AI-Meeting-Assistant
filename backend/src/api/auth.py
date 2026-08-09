"""
Authentication API routes.

Handles login, registration, token refresh, and logout endpoints.
"""

from fastapi import APIRouter, Depends, Request

from src.api.deps import CurrentUser, DBSession, get_client_ip, get_user_agent
from src.schemas.auth import LoginRequest, RegisterRequest, RefreshTokenRequest, TokenResponse, AuthUserResponse
from src.schemas.common import MessageResponse
from src.services.auth_service import AuthService

router = APIRouter()


@router.post("/register", response_model=dict)
async def register(data: RegisterRequest, request: Request, db: DBSession):
    """Register a new user and organization."""
    service = AuthService(db)
    user, tokens = await service.register(data, ip_address=get_client_ip(request))
    return {"user": user.model_dump(), "tokens": tokens.model_dump()}


@router.post("/login", response_model=dict)
async def login(data: LoginRequest, request: Request, db: DBSession):
    """Authenticate and receive JWT tokens."""
    service = AuthService(db)
    user, tokens = await service.login(data, ip_address=get_client_ip(request), user_agent=get_user_agent(request))
    return {"user": user.model_dump(), "tokens": tokens.model_dump()}


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(data: RefreshTokenRequest, db: DBSession):
    """Refresh access token using a valid refresh token."""
    service = AuthService(db)
    return await service.refresh(data.refresh_token)


@router.post("/logout", response_model=MessageResponse)
async def logout(user: CurrentUser, db: DBSession):
    """Logout and invalidate session."""
    service = AuthService(db)
    await service.logout(user.user_id)
    return MessageResponse(message="Logged out successfully")
