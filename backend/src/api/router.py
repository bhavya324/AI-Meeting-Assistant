"""
Main API router aggregator.

Registers all module-specific routers under the /api prefix.
"""

from fastapi import APIRouter

from src.api.auth import router as auth_router
from src.api.users import router as users_router
from src.api.meetings import router as meetings_router
from src.api.transcripts import router as transcripts_router
from src.api.summaries import router as summaries_router
from src.api.action_items import router as action_items_router
from src.api.tasks import router as tasks_router
from src.api.knowledge import router as knowledge_router
from src.api.settings import router as settings_router

api_router = APIRouter()

api_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users_router, prefix="/users", tags=["Users"])
api_router.include_router(meetings_router, prefix="/meetings", tags=["Meetings"])
api_router.include_router(transcripts_router, prefix="/meetings", tags=["Transcripts"])
api_router.include_router(summaries_router, prefix="/meetings", tags=["Summaries"])
api_router.include_router(action_items_router, prefix="/meetings", tags=["Action Items"])
api_router.include_router(tasks_router, prefix="/tasks", tags=["Tasks"])
api_router.include_router(knowledge_router, prefix="/knowledge", tags=["Knowledge Base"])
api_router.include_router(settings_router, prefix="/settings", tags=["Settings"])
