"""Add cleaned transcript fields to utterances.

Revision ID: 002_cleaned_transcripts
Revises: 001_initial_schema
Create Date: 2026-07-14 00:00:00.000000
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "002_cleaned_transcripts"
down_revision: Union[str, None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("utterances", sa.Column("raw_text", sa.Text(), nullable=True))
    op.add_column("utterances", sa.Column("cleaned_text", sa.Text(), nullable=True))
    op.add_column(
        "utterances",
        sa.Column("cleaning_status", sa.String(length=50), server_default="raw", nullable=False),
    )
    op.execute("UPDATE utterances SET raw_text = text WHERE raw_text IS NULL")
    op.alter_column("utterances", "cleaning_status", server_default=None)


def downgrade() -> None:
    op.drop_column("utterances", "cleaning_status")
    op.drop_column("utterances", "cleaned_text")
    op.drop_column("utterances", "raw_text")
