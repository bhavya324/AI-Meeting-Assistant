"""
LLM extraction module.

Orchestrates LLM calls for meeting summary, action item, domain extraction,
and transcript cleanup. Uses Pydantic models for output validation.
"""

from typing import List, Dict, Any
from pydantic import BaseModel, Field, field_validator
import structlog
from src.llm.client import OllamaClient
from src.llm.prompts import (
    SYSTEM_PROMPT, build_summary_prompt,
    build_action_items_prompt, build_domain_detection_prompt,
    TRANSCRIPT_RECONCILIATION_SYSTEM_PROMPT,
    build_transcript_reconciliation_prompt,
)

logger = structlog.get_logger(__name__)


class SummaryOutput(BaseModel):
    """Pydantic model for validated summary output."""
    summary: str
    domain: str = "general"
    duration_covered: str = ""
    participant_summary: str = ""
    tone: str = ""


class ActionItemOutput(BaseModel):
    """Single action item."""
    content: str
    assignee_name: str | None = None
    priority: str = "medium"
    due_date_hint: str | None = None
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)

    @field_validator("priority", mode="before")
    @classmethod
    def normalize_priority(cls, value):
        """Keep nullable LLM output from failing validation or DB inserts."""
        if not value:
            return "medium"
        return str(value).lower()


class ActionItemsOutput(BaseModel):
    """Pydantic model for validated action items output."""
    action_items: List[ActionItemOutput]


class DomainOutput(BaseModel):
    """Pydantic model for domain detection output."""
    domain: str = "general"
    sub_domain: str = ""
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)


class CleanedUtteranceOutput(BaseModel):
    """One cleaned utterance returned by transcript reconciliation."""
    sequence_number: int
    cleaned_text: str


class TranscriptReconciliationOutput(BaseModel):
    """Validated transcript reconciliation output."""
    utterances: List[CleanedUtteranceOutput]


class LLMExtractor:
    """Orchestrates LLM extraction of meeting intelligence."""

    def __init__(self):
        self.client = OllamaClient()

    async def extract_summary(self, transcript: str, context: str = "") -> Dict[str, Any]:
        """Extract meeting summary using LLM."""
        prompt = build_summary_prompt(transcript, context)
        result = await self.client.generate_json(
            prompt, system=SYSTEM_PROMPT, response_model=SummaryOutput
        )
        await logger.ainfo("Summary extracted", domain=result.get("domain"))
        return result

    async def extract_action_items(self, transcript: str, context: str = "") -> List[Dict]:
        """Extract action items from meeting transcript."""
        prompt = build_action_items_prompt(transcript, context)
        result = await self.client.generate_json(
            prompt, system=SYSTEM_PROMPT, response_model=ActionItemsOutput
        )
        return result.get("action_items", [])

    async def detect_domain(self, transcript: str) -> Dict[str, Any]:
        """Detect the business domain of a meeting."""
        prompt = build_domain_detection_prompt(transcript)
        result = await self.client.generate_json(
            prompt, system=SYSTEM_PROMPT, response_model=DomainOutput
        )
        return result

    async def reconcile_transcript(
        self,
        raw_transcript: str,
        live_transcript: str = "",
    ) -> List[Dict[str, Any]]:
        """Create cleaned transcript lines without changing facts or speaker/timing data."""
        prompt = build_transcript_reconciliation_prompt(raw_transcript, live_transcript)
        result = await self.client.generate_json(
            prompt,
            system=TRANSCRIPT_RECONCILIATION_SYSTEM_PROMPT,
            response_model=TranscriptReconciliationOutput,
            temperature=0.0,
        )
        return result.get("utterances", [])
