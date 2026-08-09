"""
Knowledge document repository.

Data access layer for knowledge base document metadata.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.knowledge_document import KnowledgeDocument
from src.repositories.base import BaseRepository


class KnowledgeRepository(BaseRepository[KnowledgeDocument]):
    """Repository for knowledge document data access operations."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(KnowledgeDocument, session)

    async def list_by_org(self, org_id: UUID, status: Optional[str] = None,
                          offset: int = 0, limit: int = 20):
        """List knowledge documents for an organization."""
        filters = {"org_id": org_id}
        if status:
            filters["status"] = status
        return await self.list_all(filters=filters, offset=offset, limit=limit)

    async def update_status(self, doc_id: UUID, status: str,
                            chunk_count: int = None, error_message: str = None):
        """Update document indexing status."""
        kwargs = {"status": status}
        if chunk_count is not None:
            kwargs["chunk_count"] = chunk_count
        if error_message is not None:
            kwargs["error_message"] = error_message
        return await self.update_by_id(doc_id, **kwargs)
