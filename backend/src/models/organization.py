"""
Organization model.

Represents a tenant organization in the multi-tenant Saar platform.
Each organization has its own users, meetings, and knowledge base.
"""

import uuid
from typing import TYPE_CHECKING, List

from sqlalchemy import String, Boolean, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base

if TYPE_CHECKING:
    from src.models.user import User
    from src.models.meeting import Meeting
    from src.models.knowledge_document import KnowledgeDocument


class Organization(Base):
    """Multi-tenant organization entity."""

    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    logo_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    settings_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Relationships
    users: Mapped[List["User"]] = relationship("User", back_populates="organization", lazy="selectin")
    meetings: Mapped[List["Meeting"]] = relationship("Meeting", back_populates="organization", lazy="selectin")
    knowledge_documents: Mapped[List["KnowledgeDocument"]] = relationship(
        "KnowledgeDocument", back_populates="organization", lazy="selectin"
    )
