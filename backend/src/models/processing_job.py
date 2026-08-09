"""
Processing job model.

Tracks background job execution for audio processing, transcription,
summarization, and other async operations managed by ARQ workers.
"""

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import String, ForeignKey, Text, DateTime, Integer, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class ProcessingJob(Base):
    """Background job tracker for async processing operations."""

    __tablename__ = "processing_jobs"

    meeting_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=True, index=True
    )
    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    job_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    # types: audio_processing, transcription, diarization, summary, action_items, knowledge_ingestion, cleanup
    status: Mapped[str] = mapped_column(String(50), default="queued", nullable=False, index=True)
    # statuses: queued, running, completed, failed, cancelled
    queue_name: Mapped[str] = mapped_column(String(50), nullable=False)
    arq_job_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    progress: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    result_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_retries: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
