"""Remove key points from meeting summaries.

Revision ID: 003_remove_key_points
Revises: 002_cleaned_transcripts
Create Date: 2026-07-21 00:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


revision: str = "003_remove_key_points"
down_revision: Union[str, None] = "002_cleaned_transcripts"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_table("key_points")


def downgrade() -> None:
    op.create_table(
        "key_points",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "summary_id",
            UUID(as_uuid=True),
            sa.ForeignKey("meeting_summaries.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("importance", sa.Integer(), nullable=False, default=1),
        sa.Column("sequence_number", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
