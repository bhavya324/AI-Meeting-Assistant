"""
Action item extraction worker.

Background job for extracting action items from meeting transcripts
using the LLM and storing them for human review.
"""

import structlog
from uuid import UUID
from src.core.database import async_session_factory
from src.repositories.utterance_repository import UtteranceRepository
from src.repositories.action_item_repository import ActionItemRepository
from src.llm.extractor import LLMExtractor
from src.rag.retriever import RAGRetriever
from src.services.transcript_formatter import format_utterances_for_intelligence

logger = structlog.get_logger(__name__)


async def extract_action_items(ctx, meeting_id: str, org_id: str):
    """Extract action items from a meeting transcript using LLM."""
    await logger.ainfo("Starting action item extraction", meeting_id=meeting_id)

    async with async_session_factory() as session:
        utt_repo = UtteranceRepository(session)
        utterances = await utt_repo.list_by_meeting(UUID(meeting_id))

    if not utterances:
        return {"meeting_id": meeting_id, "action_items": 0}

    transcript = format_utterances_for_intelligence(utterances)

    # RAG context
    context = ""
    try:
        retriever = RAGRetriever()
        results = await retriever.query(transcript[:1000], "knowledge_base", org_id, 5)
        if results:
            context = "\n\n".join(r.content for r in results)
    except Exception:
        pass

    # Extract action items
    extractor = LLMExtractor()
    items = await extractor.extract_action_items(transcript, context)

    # Store in database
    async with async_session_factory() as session:
        action_repo = ActionItemRepository(session)
        for i, item in enumerate(items):
            content = (item.get("content") or "").strip()
            if not content:
                continue
            await action_repo.create(
                meeting_id=UUID(meeting_id),
                content=content,
                assignee_name=item.get("assignee_name"),
                priority=item.get("priority") or "medium",
                confidence=item.get("confidence", 0.8),
                sequence_number=i,
                status="extracted",
            )
        await session.commit()

    await logger.ainfo("Action items extracted", meeting_id=meeting_id, count=len(items))
    return {"meeting_id": meeting_id, "action_items": len(items)}
