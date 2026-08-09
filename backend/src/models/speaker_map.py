"""
Speaker map model.

Maps diarization-generated speaker IDs to human-readable labels.
Allows users to assign real names to detected speakers after recording.
"""

import uuid
from sqlalchemy import String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from typing import TYPE_CHECKING

from src.models.base import Base

if TYPE_CHECKING:
    from src.models.meeting import Meeting


class SpeakerMap(Base):
    """Mapping from diarization speaker IDs to human-readable names."""

    __tablename__ = "speaker_maps"

    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    speaker_id: Mapped[str] = mapped_column(String(100), nullable=False)
    speaker_label: Mapped[str] = mapped_column(String(255), nullable=False)
    speaker_email: Mapped[str | None] = mapped_column(String(255), nullable=True)

    meeting: Mapped["Meeting"] = relationship("Meeting", back_populates="speaker_maps")
