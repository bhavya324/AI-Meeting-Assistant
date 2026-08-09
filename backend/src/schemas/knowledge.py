"""
Knowledge base schemas.

Request and response models for knowledge document management and RAG queries.
"""

from datetime import datetime
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field

from src.schemas.common import SaarBaseSchema


class KnowledgeDocumentResponse(SaarBaseSchema):
    """Knowledge document metadata."""
    id: UUID
    title: str
    filename: str
    file_type: str
    file_size: Optional[int] = None
    chunk_count: Optional[int] = None
    status: str
    description: Optional[str] = None
    created_at: datetime


class KnowledgeUploadRequest(BaseModel):
    """Metadata for knowledge document upload."""
    title: str = Field(min_length=1, max_length=500)
    description: Optional[str] = None


class KnowledgeQueryRequest(BaseModel):
    """RAG query against the knowledge base."""
    query: str = Field(min_length=1, max_length=2000)
    collection: str = Field(default="knowledge_base", pattern="^(knowledge_base|meeting_transcripts)$")
    top_k: int = Field(default=5, ge=1, le=20)
    meeting_id: Optional[UUID] = None


class KnowledgeQueryResult(BaseModel):
    """Single RAG query result."""
    content: str
    source: str
    relevance_score: float
    metadata: dict = {}


class KnowledgeQueryResponse(BaseModel):
    """RAG query response with results and optional AI answer."""
    query: str
    results: List[KnowledgeQueryResult]
    answer: Optional[str] = None
