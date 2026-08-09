"""
FastAPI application factory and entry point.

Creates the Saar platform application with lifespan management,
router registration, middleware setup, and exception handlers.
"""

from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.core.config import get_settings
from src.core.database import init_db, close_db
from src.core.exceptions import SaarException
from src.core.local_setup import ensure_local_jwt_keys
from src.core.middleware import AuditLogMiddleware, RateLimitMiddleware, RequestIDMiddleware
from src.core.redis import init_redis, close_redis
from src.schemas.common import HealthResponse

settings = get_settings()
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown events."""
    # ── Startup ──────────────────────────────────
    await logger.ainfo("Starting Saar platform", version=settings.app_version)
    ensure_local_jwt_keys(settings)
    await init_db()
    await init_redis()
    await logger.ainfo("All services initialized successfully")
    yield
    # ── Shutdown ─────────────────────────────────
    await logger.ainfo("Shutting down Saar platform")
    await close_db()
    await close_redis()
    await logger.ainfo("All services shut down cleanly")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title="Saar AI Meeting Intelligence Platform",
        description="Enterprise meeting intelligence with real-time transcription, "
                    "summarization, action item extraction, and task management.",
        version=settings.app_version,
        docs_url="/docs" if settings.app_debug else None,
        redoc_url="/redoc" if settings.app_debug else None,
        lifespan=lifespan,
    )

    # ── CORS ─────────────────────────────────────
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Custom Middleware (order matters: last added = first executed) ──
    application.add_middleware(AuditLogMiddleware)
    application.add_middleware(RateLimitMiddleware)
    application.add_middleware(RequestIDMiddleware)

    # ── Exception Handlers ───────────────────────
    @application.exception_handler(SaarException)
    async def saar_exception_handler(request: Request, exc: SaarException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "error": exc.detail},
        )

    @application.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception):
        await logger.aerror("Unhandled exception", error=str(exc), path=str(request.url))
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    # ── Health Check ─────────────────────────────
    @application.get("/health", response_model=HealthResponse, tags=["Health"])
    async def health_check():
        return HealthResponse(status="healthy", version=settings.app_version)

    # ── Register Routers ─────────────────────────
    from src.api.router import api_router
    application.include_router(api_router, prefix="/api")

    # ── Register WebSocket ───────────────────────
    from src.websocket.handlers import register_websocket_routes
    register_websocket_routes(application)

    return application


app = create_app()
