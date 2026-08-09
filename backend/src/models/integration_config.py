"""
Integration config model.

Stores configuration for external integrations (Jira, Asana, Slack).
Designed for future extensibility — not active in V1.
"""

import uuid
from sqlalchemy import String, ForeignKey, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base


class IntegrationConfig(Base):
    """Configuration for external service integrations (future use)."""

    __tablename__ = "integration_configs"

    org_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    integration_type: Mapped[str] = mapped_column(String(50), nullable=False)
    # types: jira, asana, slack, mcp
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    config_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    credentials_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    webhook_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
