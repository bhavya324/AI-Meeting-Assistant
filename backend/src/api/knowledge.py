"""
Knowledge base API routes.

Handles document upload, listing, deletion, and RAG queries.
"""

from typing import List
from uuid import UUID
from fastapi import APIRouter, File, Form, Query, UploadFile
from src.api.deps import CurrentUser, DBSession
from src.schemas.common import PaginatedResponse, MessageResponse
from src.schemas.knowledge import KnowledgeDocumentResponse, KnowledgeUploadRequest, KnowledgeQueryRequest, KnowledgeQueryResponse
from src.services.knowledge_service import KnowledgeService

router = APIRouter()


@router.post("/upload", response_model=KnowledgeDocumentResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    description: str = Form(None),
    user: CurrentUser = None,
    db: DBSession = None,
):
    """Upload a document to the knowledge base."""
    service = KnowledgeService(db)
    metadata = KnowledgeUploadRequest(title=title, description=description)
    return await service.upload_document(file, metadata, user.org_id, user.user_id)


@router.get("", response_model=PaginatedResponse[KnowledgeDocumentResponse])
async def list_documents(user: CurrentUser, db: DBSession,
                         page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    """List knowledge base documents."""
    service = KnowledgeService(db)
    docs, total = await service.list_documents(user.org_id, (page-1)*page_size, page_size)
    return PaginatedResponse.create(docs, total, page, page_size)


@router.delete("/{doc_id}", response_model=MessageResponse)
async def delete_document(doc_id: UUID, user: CurrentUser, db: DBSession):
    """Delete a knowledge base document."""
    service = KnowledgeService(db)
    await service.delete_document(doc_id, user.org_id)
    return MessageResponse(message="Document deleted successfully")


@router.post("/query", response_model=KnowledgeQueryResponse)
async def query_knowledge_base(data: KnowledgeQueryRequest, user: CurrentUser, db: DBSession):
    """Query the knowledge base using RAG."""
    from src.rag.retriever import RAGRetriever
    retriever = RAGRetriever()
    results = await retriever.query(data.query, data.collection, str(user.org_id), data.top_k)
    return KnowledgeQueryResponse(query=data.query, results=results)
