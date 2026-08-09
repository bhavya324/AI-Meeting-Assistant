"""
Security utilities for JWT token management and password hashing.

Implements RS256 JWT tokens with access/refresh token pattern,
bcrypt password hashing, and RBAC role-checking dependencies.
"""

from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Optional
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from src.core.config import get_settings

settings = get_settings()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security_scheme = HTTPBearer()


class UserRole(str, Enum):
    """Enumeration of available user roles for RBAC."""
    ADMIN = "admin"
    ORGANISER = "organiser"
    MEMBER = "member"
    VIEWER = "viewer"


ROLE_HIERARCHY = {
    UserRole.ADMIN: 4,
    UserRole.ORGANISER: 3,
    UserRole.MEMBER: 2,
    UserRole.VIEWER: 1,
}


def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt.

    bcrypt silently truncates passwords longer than 72 bytes.
    We enforce the truncation explicitly to avoid the ValueError from
    newer passlib versions that raise instead of silently truncating.
    """
    return pwd_context.hash(password.encode()[:72])


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against its bcrypt hash."""
    return pwd_context.verify(plain_password.encode()[:72], hashed_password)


def create_access_token(
    user_id: UUID,
    org_id: UUID,
    role: str,
    extra_claims: Optional[dict[str, Any]] = None,
) -> str:
    """
    Create a signed JWT access token with RS256.

    The token contains user_id, org_id, role, and standard claims
    (iss, iat, exp, sub). Expires after configured minutes.
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "org_id": str(org_id),
        "role": role,
        "type": "access",
        "iss": settings.app_name,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_expire_minutes),
    }
    if extra_claims:
        payload.update(extra_claims)

    private_key = settings.get_jwt_private_key()
    if not private_key:
        raise RuntimeError("JWT private key not found. Generate RSA keys first.")

    return jwt.encode(payload, private_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: UUID, org_id: UUID, role: str) -> str:
    """
    Create a signed JWT refresh token with RS256.

    Refresh tokens have a longer expiry and are used to obtain
    new access tokens without re-authentication.
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "org_id": str(org_id),
        "role": role,
        "type": "refresh",
        "iss": settings.app_name,
        "iat": now,
        "exp": now + timedelta(days=settings.refresh_token_expire_days),
    }

    private_key = settings.get_jwt_private_key()
    if not private_key:
        raise RuntimeError("JWT private key not found. Generate RSA keys first.")

    return jwt.encode(payload, private_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict[str, Any]:
    """
    Decode and verify a JWT token using the public key.

    Returns the token payload if valid.
    Raises HTTPException if the token is invalid, expired, or malformed.
    """
    public_key = settings.get_jwt_public_key()
    if not public_key:
        raise RuntimeError("JWT public key not found. Generate RSA keys first.")

    try:
        payload = jwt.decode(
            token,
            public_key,
            algorithms=[settings.jwt_algorithm],
            issuer=settings.app_name,
        )
        return payload
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid authentication token: {str(exc)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


class TokenPayload:
    """Parsed JWT token payload with typed fields."""

    def __init__(self, payload: dict[str, Any]) -> None:
        self.user_id: UUID = UUID(payload["sub"])
        self.org_id: UUID = UUID(payload["org_id"])
        self.role: str = payload["role"]
        self.token_type: str = payload.get("type", "access")


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
) -> TokenPayload:
    """
    FastAPI dependency to extract and validate the current user from JWT.

    Returns a TokenPayload with user_id, org_id, and role.
    """
    payload = decode_token(credentials.credentials)
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type. Access token required.",
        )
    return TokenPayload(payload)


def require_role(minimum_role: UserRole):
    """
    Factory that returns a FastAPI dependency enforcing a minimum role level.

    Usage:
        @router.get("/admin", dependencies=[Depends(require_role(UserRole.ADMIN))])
    """
    async def role_checker(
        current_user: TokenPayload = Depends(get_current_user),
    ) -> TokenPayload:
        user_level = ROLE_HIERARCHY.get(UserRole(current_user.role), 0)
        required_level = ROLE_HIERARCHY.get(minimum_role, 0)
        if user_level < required_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required role: {minimum_role.value}",
            )
        return current_user

    return role_checker
