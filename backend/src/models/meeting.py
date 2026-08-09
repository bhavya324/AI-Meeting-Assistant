"""
Meeting model.

Represents a meeting session captured by Saar. Tracks the meeting lifecycle
from recording through processing to completed analysis.
"""

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import String, ForeignKey, Text, DateTime, Integer, Float
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base

if TYPE_CHECKING:
    from src.models.organization import Organization
    from src.models.user import User
    from src.models.utterance import Utterance
    from src.models.speaker_map import SpeakerMap
    from src.models.summary import MeetingSummary
    from src.models.action_item import ActionItem


class Meeting(Base):
    """Meeting session with recording, processing status, and analysis results."""

    __tablename__ = "meetings"

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    platform: Mapped[str] = mapped_column(String(50), nullable=False)  # google_meet, teams, zoom
    status: Mapped[str] = mapped_column(String(50), default="scheduled", nullable=False, index=True)
    # statuses: scheduled, recording, processing, completed, failed
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    audio_file_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    participant_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    language: Mapped[str] = mapped_column(String(20), default="hi-en", nullable=False)
    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    organization: Mapped["Organization"] = relationship("Organization", back_populates="meetings")
    created_by_user: Mapped[Optional["User"]] = relationship("User", back_populates="meetings")
    utterances: Mapped[List["Utterance"]] = relationship("Utterance", back_populates="meeting", lazy="selectin",
                                                          cascade="all, delete-orphan")
    speaker_maps: Mapped[List["SpeakerMap"]] = relationship("SpeakerMap", back_populates="meeting", lazy="selectin",
                                                             cascade="all, delete-orphan")
    summaries: Mapped[List["MeetingSummary"]] = relationship("MeetingSummary", back_populates="meeting", lazy="selectin",
                                                              cascade="all, delete-orphan")
    action_items: Mapped[List["ActionItem"]] = relationship("ActionItem", back_populates="meeting", lazy="selectin",
                                                             cascade="all, delete-orphan")
