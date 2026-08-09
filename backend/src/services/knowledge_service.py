"""
Knowledge base service.

Handles document upload, indexing trigger, and RAG queries.
"""

import os
import uuid as uuid_mod
from typing import List
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import get_settings
from src.core.exceptions import FileUploadException, NotFoundException
from src.repositories.knowledge_repository import KnowledgeRepository
from src.repositories.audit_log_repository import AuditLogRepository
from src.schemas.knowledge import KnowledgeDocumentResponse, KnowledgeUploadRequest

settings = get_settings()
ALLOWED_TYPES = {"pdf", "docx", "pptx", "txt", "md", "csv"}


class KnowledgeService:
    """Service for knowledge base document management."""

    def __init__(self, session: AsyncSession) -> None:
        self.knowledge_repo = KnowledgeRepository(session)
        self.audit_repo = AuditLogRepository(session)

    async def upload_document(self, file: UploadFile, metadata: KnowledgeUploadRequest,
                               org_id: UUID, user_id: UUID) -> KnowledgeDocumentResponse:
        """Upload and register a knowledge document for indexing."""
        ext = file.filename.rsplit(".", 1)[-1].lower() if file.filename else ""
        if ext not in ALLOWED_TYPES:
            raise FileUploadException(f"Unsupported file type: {ext}. Allowed: {ALLOWED_TYPES}")

        # Save file to disk
        file_id = str(uuid_mod.uuid4())
        file_dir = os.path.join(settings.upload_dir, str(org_id), "knowledge")
        os.makedirs(file_dir, exist_ok=True)
        file_path = os.path.join(file_dir, f"{file_id}.{ext}")

        content = await file.read()
        if len(content) > settings.max_upload_size_bytes:
            raise FileUploadException("File exceeds maximum upload size")
        with open(file_path, "wb") as f:
            f.write(content)

        doc = await self.knowledge_repo.create(
            org_id=org_id, title=metadata.title, filename=file.filename,
            file_path=file_path, file_type=ext, file_size=len(content),
            mime_type=file.content_type, description=metadata.description,
            uploaded_by=user_id,
        )

        # Enqueue indexing job
        from src.core.redis import get_redis
        from arq.connections import ArqRedis
        redis = get_redis()
        arq_redis = ArqRedis(redis.connection_pool)
        await arq_redis.enqueue_job(
            "ingest_knowledge_document",
            str(doc.id),
            str(org_id),
            _queue_name=settings.arq_queue_name,
        )

        await self.audit_repo.log_action(
            user_id=user_id, org_id=org_id, action="knowledge_upload",
            resource_type="knowledge_document", resource_id=str(doc.id),
        )
        return KnowledgeDocumentResponse.model_validate(doc)

    async def list_documents(self, org_id: UUID, offset: int = 0, limit: int = 20):
        """List knowledge documents for an organization."""
        docs, total = await self.knowledge_repo.list_by_org(org_id, offset=offset, limit=limit)
        return [KnowledgeDocumentResponse.model_validate(d) for d in docs], total

    async def delete_document(self, doc_id: UUID, org_id: UUID) -> bool:
        """Delete a knowledge document and its chunks."""
        doc = await self.knowledge_repo.get_by_id(doc_id)
        if not doc or doc.org_id != org_id:
            raise NotFoundException("KnowledgeDocument", str(doc_id))
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
        return await self.knowledge_repo.delete_by_id(doc_id)
