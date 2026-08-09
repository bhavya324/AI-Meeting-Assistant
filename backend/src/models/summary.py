"""
Meeting summary model.

Stores AI-generated meeting summaries including executive summary,
detailed breakdown, and domain classification.
"""

import uuid
from sqlalchemy import String, ForeignKey, Text, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING

from src.models.base import Base

if TYPE_CHECKING:
    from src.models.meeting import Meeting


class MeetingSummary(Base):
    """AI-generated meeting summary."""

    __tablename__ = "meeting_summaries"

    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    summary_type: Mapped[str] = mapped_column(String(50), default="executive", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[str | None] = mapped_column(String(100), nullable=True)
    model_used: Mapped[str] = mapped_column(String(100), nullable=False)
    token_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="generated", nullable=False)

    meeting: Mapped["Meeting"] = relationship("Meeting", back_populates="summaries")
