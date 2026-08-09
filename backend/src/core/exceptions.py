"""
Custom exception hierarchy for the Saar platform.

Provides typed exceptions that map to HTTP status codes, enabling
consistent error handling across all API endpoints.
"""

from typing import Any, Optional


class SaarException(Exception):
    """Base exception for all Saar platform errors."""

    def __init__(self, message: str = "An unexpected error occurred",
                 status_code: int = 500, detail: Optional[Any] = None) -> None:
        self.message = message
        self.status_code = status_code
        self.detail = detail
        super().__init__(self.message)


class NotFoundException(SaarException):
    """Resource not found."""
    def __init__(self, resource: str = "Resource", resource_id: str = "") -> None:
        msg = f"{resource} with id '{resource_id}' not found" if resource_id else f"{resource} not found"
        super().__init__(message=msg, status_code=404, detail=msg)


class AlreadyExistsException(SaarException):
    """Resource already exists."""
    def __init__(self, resource: str = "Resource", field: str = "", value: str = "") -> None:
        msg = f"{resource} with {field} '{value}' already exists" if field else f"{resource} already exists"
        super().__init__(message=msg, status_code=409, detail=msg)


class AuthenticationException(SaarException):
    """Authentication failed."""
    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(message=message, status_code=401, detail=message)


class AuthorizationException(SaarException):
    """Insufficient permissions."""
    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message=message, status_code=403, detail=message)


class ValidationException(SaarException):
    """Validation error."""
    def __init__(self, message: str = "Validation error", errors: Optional[list] = None) -> None:
        super().__init__(message=message, status_code=422, detail=errors or [message])


class RateLimitException(SaarException):
    """Rate limit exceeded."""
    def __init__(self) -> None:
        super().__init__(message="Rate limit exceeded", status_code=429, detail="Rate limit exceeded")


class ExternalServiceException(SaarException):
    """External service failure."""
    def __init__(self, service: str = "External service", message: str = "") -> None:
        msg = f"{service} error: {message}" if message else f"{service} error"
        super().__init__(message=msg, status_code=502, detail=msg)


class ProcessingException(SaarException):
    """Processing failure."""
    def __init__(self, message: str = "Processing failed") -> None:
        super().__init__(message=message, status_code=500, detail=message)


class FileUploadException(SaarException):
    """File upload failure."""
    def __init__(self, message: str = "File upload failed") -> None:
        super().__init__(message=message, status_code=400, detail=message)
