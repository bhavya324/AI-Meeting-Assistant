"""
RAG retriever module.

Retrieves the top-K documents from ChromaDB using cosine distance.
"""

from typing import List
import structlog
from src.core.config import get_settings
from src.rag.embeddings import EmbeddingService
from src.rag.vector_store import VectorStore
from src.schemas.knowledge import KnowledgeQueryResult

settings = get_settings()
logger = structlog.get_logger(__name__)

class RAGRetriever:
    """Retrieve and rerank documents from the vector store."""

    def __init__(self):
        self.embedding_service = EmbeddingService()

    async def query(self, query: str, collection: str = "knowledge_base",
                    org_id: str = None, top_k: int = 5) -> List[KnowledgeQueryResult]:
        """
        Full RAG retrieval pipeline:
        1. Embed the query using nomic-embed-text
        2. Retrieve top-20 from ChromaDB
        3. Convert cosine distance into a relevance score
        4. Return the top results
        """
        # Step 1: Embed query
        query_embedding = await self.embedding_service.embed_text(query)

        # Step 2: Retrieve from ChromaDB
        store = VectorStore(collection)
        where_filter = {"org_id": org_id} if org_id else None
        results = store.query(
            query_embedding, n_results=settings.rag_top_k_retrieval, where=where_filter
        )

        if not results or not results.get("documents") or not results["documents"][0]:
            return []

        documents = results["documents"][0]
        metadatas = results["metadatas"][0] if results.get("metadatas") else [{}] * len(documents)
        distances = results["distances"][0] if results.get("distances") else [0.0] * len(documents)

        # Chroma returns cosine results nearest-first. Convert distance to a
        # stable 0..1 score without loading a second local ML model.
        ranked_results = []
        for doc, meta, distance in zip(documents, metadatas, distances):
            ranked_results.append(KnowledgeQueryResult(
                content=doc,
                source=meta.get("source", "unknown"),
                relevance_score=1.0 / (1.0 + max(0.0, float(distance))),
                metadata=meta,
            ))
        return ranked_results[:top_k]
