"""
RAG knowledge ingestion worker.

Background job for parsing, chunking, embedding, and indexing
knowledge documents uploaded to the platform.
"""

import structlog
from uuid import UUID
from src.core.database import async_session_factory
from src.repositories.knowledge_repository import KnowledgeRepository
from src.rag.chunker import DocumentChunker
from src.rag.embeddings import EmbeddingService
from src.rag.vector_store import VectorStore

logger = structlog.get_logger(__name__)


async def ingest_knowledge_document(ctx, doc_id: str, org_id: str):
    """Parse, chunk, embed, and index a knowledge document."""
    await logger.ainfo("Starting knowledge ingestion", doc_id=doc_id)

    async with async_session_factory() as session:
        repo = KnowledgeRepository(session)
        doc = await repo.get_by_id(UUID(doc_id))
        if not doc:
            await logger.aerror("Document not found", doc_id=doc_id)
            return
        await repo.update_status(UUID(doc_id), "processing")
        await session.commit()

    try:
        # Parse and chunk the document
        chunker = DocumentChunker()
        chunks = await chunker.chunk_file(doc.file_path)

        if not chunks:
            async with async_session_factory() as session:
                repo = KnowledgeRepository(session)
                await repo.update_status(UUID(doc_id), "failed", error_message="No content extracted")
                await session.commit()
            return

        # Add org_id and doc_id to metadata
        for chunk in chunks:
            chunk["metadata"]["org_id"] = org_id
            chunk["metadata"]["doc_id"] = doc_id

        # Generate embeddings
        embedding_service = EmbeddingService()
        texts = [c["text"] for c in chunks]
        embeddings = await embedding_service.embed_batch(texts)

        # Store in ChromaDB
        store = VectorStore("knowledge_base")
        store.add_documents(
            texts=texts,
            embeddings=embeddings,
            metadatas=[c["metadata"] for c in chunks],
        )

        # Update status
        async with async_session_factory() as session:
            repo = KnowledgeRepository(session)
            await repo.update_status(UUID(doc_id), "indexed", chunk_count=len(chunks))
            await session.commit()

        await logger.ainfo("Knowledge document indexed", doc_id=doc_id, chunks=len(chunks))

    except Exception as e:
        await logger.aerror("Knowledge ingestion failed", doc_id=doc_id, error=str(e))
        async with async_session_factory() as session:
            repo = KnowledgeRepository(session)
            await repo.update_status(UUID(doc_id), "failed", error_message=str(e))
            await session.commit()
