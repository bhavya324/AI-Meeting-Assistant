"""
Utterance/transcript schemas.

Request and response models for transcript viewing and search.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel

from src.schemas.common import SaarBaseSchema


class UtteranceResponse(SaarBaseSchema):
    """Single utterance in a transcript."""
    id: UUID
    meeting_id: UUID
    speaker_id: str
    speaker_label: Optional[str] = None
    text: str
    raw_text: Optional[str] = None
    cleaned_text: Optional[str] = None
    cleaning_status: str = "raw"
    start_time: float
    end_time: float
    confidence: Optional[float] = None
    language: str
    sequence_number: int


class TranscriptSearchRequest(BaseModel):
    """Search within meeting transcripts."""
    query: str
    meeting_id: Optional[UUID] = None
    limit: int = 20


class TranscriptSearchResult(BaseModel):
    """Search result for transcript query."""
    utterance_id: UUID
    meeting_id: UUID
    meeting_title: str
    speaker_label: Optional[str] = None
    text: str
    start_time: float
    relevance_score: float
