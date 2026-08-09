"""
Summary generation worker.

Background job for generating meeting summaries using the LLM with optional
RAG context from the knowledge base.
"""

import structlog
from uuid import UUID
from src.core.database import async_session_factory
from src.core.config import get_settings
from src.repositories.utterance_repository import UtteranceRepository
from src.repositories.summary_repository import SummaryRepository
from src.llm.extractor import LLMExtractor
from src.rag.retriever import RAGRetriever
from src.services.transcript_formatter import format_utterances_for_intelligence

settings = get_settings()
logger = structlog.get_logger(__name__)


async def generate_summary(ctx, meeting_id: str, org_id: str,
                           summary_type: str = "executive", force: bool = False):
    """Generate a meeting summary using LLM + RAG."""
    await logger.ainfo("Starting summary generation", meeting_id=meeting_id)

    # Get transcript
    async with async_session_factory() as session:
        utt_repo = UtteranceRepository(session)
        utterances = await utt_repo.list_by_meeting(UUID(meeting_id))

    if not utterances:
        await logger.awarning("No utterances for summary", meeting_id=meeting_id)
        return {"meeting_id": meeting_id, "status": "no_transcript"}

    transcript = format_utterances_for_intelligence(utterances)

    # RAG context retrieval
    context = ""
    try:
        retriever = RAGRetriever()
        rag_results = await retriever.query(
            transcript[:1000], "knowledge_base", org_id, top_k=5
        )
        if rag_results:
            context = "\n\n".join(r.content for r in rag_results)
    except Exception as e:
        await logger.awarning("RAG retrieval failed, proceeding without context", error=str(e))

    # LLM extraction
    extractor = LLMExtractor()

    # Generate summary
    summary_data = await extractor.extract_summary(transcript, context)

    # Store in database
    async with async_session_factory() as session:
        summary_repo = SummaryRepository(session)

        # Get version number
        existing = await summary_repo.get_by_meeting(UUID(meeting_id), summary_type)
        version = (existing.version + 1) if existing else 1

        summary = await summary_repo.create(
            meeting_id=UUID(meeting_id),
            summary_type=summary_type,
            content=summary_data.get("summary", ""),
            domain=summary_data.get("domain"),
            model_used=settings.llm_model,
            version=version,
            status="generated",
        )
        await session.commit()

    await logger.ainfo("Summary generated", meeting_id=meeting_id, version=version)
    return {"meeting_id": meeting_id, "summary_id": str(summary.id)}
