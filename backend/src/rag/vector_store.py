"""
ChromaDB vector store wrapper.

Manages collections for knowledge_base and meeting_transcripts.
Provides insert, query, and delete operations.
"""

from typing import List, Dict, Optional
import uuid
import chromadb
import structlog
from src.core.config import get_settings

settings = get_settings()
logger = structlog.get_logger(__name__)

_client = None


def get_chroma_client() -> chromadb.HttpClient:
    """Get or create ChromaDB HTTP client singleton."""
    global _client
    if _client is None:
        _client = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
        logger.info("ChromaDB client initialized", url=settings.chroma_url)
    return _client


class VectorStore:
    """ChromaDB vector store for RAG operations."""

    def __init__(self, collection_name: str = "knowledge_base"):
        self.client = get_chroma_client()
        self.collection_name = collection_name
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add_documents(self, texts: List[str], embeddings: List[List[float]],
                      metadatas: List[Dict], ids: List[str] = None) -> List[str]:
        """Add documents with embeddings to the collection."""
        if not ids:
            ids = [str(uuid.uuid4()) for _ in texts]
        self.collection.add(
            documents=texts, embeddings=embeddings,
            metadatas=metadatas, ids=ids,
        )
        logger.info("Added documents to vector store",
                     collection=self.collection_name, count=len(texts))
        return ids

    def query(self, query_embedding: List[float], n_results: int = 20,
              where: Dict = None) -> Dict:
        """Query the collection by embedding similarity."""
        kwargs = {"query_embeddings": [query_embedding], "n_results": n_results}
        if where:
            kwargs["where"] = where
        results = self.collection.query(**kwargs)
        return results

    def delete_by_metadata(self, key: str, value: str) -> None:
        """Delete documents matching a metadata filter."""
        self.collection.delete(where={key: value})
        logger.info("Deleted documents from vector store",
                     collection=self.collection_name, filter_key=key, filter_value=value)

    def delete_by_ids(self, ids: List[str]) -> None:
        """Delete documents by their IDs."""
        self.collection.delete(ids=ids)

    def get_count(self) -> int:
        """Get the total number of documents in the collection."""
        return self.collection.count()
