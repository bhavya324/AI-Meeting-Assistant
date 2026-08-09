"""
Embedding generation module.

Uses nomic-embed-text via Ollama for generating text embeddings.
Supports single and batch embedding generation.
"""

from typing import List
import httpx
import structlog
from src.core.config import get_settings

settings = get_settings()
logger = structlog.get_logger(__name__)


class EmbeddingService:
    """Generate text embeddings using nomic-embed-text via Ollama."""

    def __init__(self):
        self.base_url = settings.ollama_base_url
        self.model = settings.embedding_model

    async def embed_text(self, text: str) -> List[float]:
        """Generate embedding for a single text."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/api/embeddings",
                json={"model": self.model, "prompt": text},
            )
            response.raise_for_status()
            data = response.json()
            return data["embedding"]

    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for a batch of texts."""
        embeddings = []
        async with httpx.AsyncClient(timeout=60.0) as client:
            for text in texts:
                response = await client.post(
                    f"{self.base_url}/api/embeddings",
                    json={"model": self.model, "prompt": text},
                )
                response.raise_for_status()
                data = response.json()
                embeddings.append(data["embedding"])
        return embeddings
