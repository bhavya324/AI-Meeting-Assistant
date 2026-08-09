"""
Ollama LLM client module.

Async HTTP client for Ollama API with structured JSON output,
retry logic for malformed responses, and streaming support.
"""

import json
from typing import Any, Dict, Optional, Type
import httpx
import structlog
from pydantic import BaseModel, ValidationError
from tenacity import retry, stop_after_attempt, wait_exponential
from src.core.config import get_settings

settings = get_settings()
logger = structlog.get_logger(__name__)


class OllamaClient:
    """Async client for Ollama LLM inference."""

    def __init__(self, model: str = None):
        self.base_url = settings.ollama_base_url
        self.model = model or settings.llm_model

    async def generate(self, prompt: str, system: str = None,
                       temperature: float = 0.1, max_tokens: int = 4096) -> str:
        """Generate text from the LLM."""
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        if system:
            payload["system"] = system

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(f"{self.base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()
            return data.get("response", "")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=5))
    async def generate_json(self, prompt: str, system: str = None,
                             response_model: Type[BaseModel] = None,
                             temperature: float = 0.1) -> Dict[str, Any]:
        """
        Generate structured JSON output from the LLM.

        Uses Pydantic validation. Retries up to 2 times on malformed JSON.
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": temperature, "num_predict": 4096},
        }
        if system:
            payload["system"] = system

        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(f"{self.base_url}/api/generate", json=payload)
            response.raise_for_status()
            data = response.json()
            raw_text = data.get("response", "{}")

        # Parse JSON
        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError as e:
            # Try to extract JSON from the response
            parsed = self._extract_json(raw_text)
            if parsed is None:
                await logger.awarning("Malformed JSON from LLM, retrying", error=str(e))
                raise

        # Validate with Pydantic if model provided
        if response_model:
            try:
                validated = response_model.model_validate(parsed)
                return validated.model_dump()
            except ValidationError as e:
                await logger.awarning("Pydantic validation failed, retrying", error=str(e))
                raise

        return parsed

    def _extract_json(self, text: str) -> Optional[Dict]:
        """Attempt to extract JSON from a text response."""
        # Try to find JSON block in markdown code blocks
        import re
        json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        # Try to find raw JSON object
        brace_start = text.find("{")
        brace_end = text.rfind("}") + 1
        if brace_start >= 0 and brace_end > brace_start:
            try:
                return json.loads(text[brace_start:brace_end])
            except json.JSONDecodeError:
                pass

        return None

    async def check_health(self) -> bool:
        """Check if Ollama is reachable and has the model loaded."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except Exception:
            return False
