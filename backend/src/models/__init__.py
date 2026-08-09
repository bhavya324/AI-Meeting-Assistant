"""
SQLAlchemy model package.

Exports all ORM models for use across the application.
All models inherit from the Base class with UUID primary keys and TIMESTAMPTZ timestamps.
"""

from src.models.base import Base
from src.models.organization import Organization
from src.models.user import User
from src.models.meeting import Meeting
from src.models.utterance import Utterance
from src.models.speaker_map import SpeakerMap
from src.models.summary import MeetingSummary
from src.models.action_item import ActionItem
from src.models.subtask import Subtask
from src.models.task import Task
from src.models.task_attachment import TaskAttachment
from src.models.task_reminder import TaskReminder
from src.models.knowledge_document import KnowledgeDocument
from src.models.integration_config import IntegrationConfig
from src.models.audit_log import AuditLog
from src.models.processing_job import ProcessingJob

__all__ = [
    "Base", "Organization", "User", "Meeting", "Utterance", "SpeakerMap",
    "MeetingSummary", "ActionItem", "Subtask", "Task",
    "TaskAttachment", "TaskReminder", "KnowledgeDocument", "IntegrationConfig",
    "AuditLog", "ProcessingJob",
]
