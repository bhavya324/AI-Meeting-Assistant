"""
Transcription indexing worker.

Background job for indexing meeting transcripts into ChromaDB
for semantic search and RAG retrieval.
"""

import structlog
from uuid import UUID
from src.core.database import async_session_factory
from src.repositories.utterance_repository import UtteranceRepository
from src.rag.chunker import DocumentChunker
from src.rag.embeddings import EmbeddingService
from src.rag.vector_store import VectorStore
from src.services.transcript_formatter import utterance_text_for_intelligence

logger = structlog.get_logger(__name__)


async def index_transcript(ctx, meeting_id: str, org_id: str):
    """Index a meeting's transcript into ChromaDB for semantic search."""
    await logger.ainfo("Starting transcript indexing", meeting_id=meeting_id)

    async with async_session_factory() as session:
        repo = UtteranceRepository(session)
        utterances = await repo.list_by_meeting(UUID(meeting_id))

    if not utterances:
        await logger.awarning("No utterances to index", meeting_id=meeting_id)
        return {"meeting_id": meeting_id, "chunks_indexed": 0}

    # Combine utterances into full transcript text
    full_text = "\n".join(
        f"[{u.speaker_id}] ({u.start_time:.1f}s - {u.end_time:.1f}s): {utterance_text_for_intelligence(u)}"
        for u in utterances
    )

    # Chunk the transcript
    chunker = DocumentChunker()
    chunks = chunker.chunk_text(full_text, source=f"meeting_{meeting_id}")

    # Add org_id and meeting_id to metadata
    for chunk in chunks:
        chunk["metadata"]["org_id"] = org_id
        chunk["metadata"]["meeting_id"] = meeting_id

    # Generate embeddings
    embedding_service = EmbeddingService()
    texts = [c["text"] for c in chunks]
    embeddings = await embedding_service.embed_batch(texts)

    # Store in ChromaDB
    store = VectorStore("meeting_transcripts")
    ids = store.add_documents(
        texts=texts,
        embeddings=embeddings,
        metadatas=[c["metadata"] for c in chunks],
    )

    # Update utterances with chroma IDs
    async with async_session_factory() as session:
        repo = UtteranceRepository(session)
        for i, utt in enumerate(utterances):
            if i < len(ids):
                await repo.update_by_id(utt.id, chroma_id=ids[i])
        await session.commit()

    await logger.ainfo("Transcript indexed", meeting_id=meeting_id, chunks=len(chunks))
    return {"meeting_id": meeting_id, "chunks_indexed": len(chunks)}
