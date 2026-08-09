"""
LLM prompt templates.

Contains prompt templates for meeting summarization, action item extraction,
domain detection, and transcript cleanup. All prompts request structured JSON.
"""

SYSTEM_PROMPT = """You are an AI meeting analyst for enterprise teams. You analyze meeting transcripts and extract structured information. Always write every user-facing value in clear, professional English, even if the transcript is in Hindi, Hinglish, or Roman Hindi. Always respond with valid JSON only. No additional text outside the JSON."""

TRANSCRIPT_RECONCILIATION_SYSTEM_PROMPT = """You reconcile speech-to-text transcripts. You are not a meeting analyst in this task. Your job is formatting, reconciliation, and conservative correction of obvious ASR word errors. Do not add facts, do not infer missing content, and do not invent missing sentences. Keep the language style of the transcript, including Hinglish and Roman Hindi. If a word or phrase is uncertain, keep it as-is."""

SUMMARY_PROMPT = """Analyze the following meeting transcript and generate a comprehensive summary in clear, professional English. Base the summary on the transcript. Use knowledge-base context only when it is provided and directly relevant; never summarize context as if it was said in the meeting.

TRANSCRIPT:
{transcript}

{context_section}

Generate a JSON response with this exact structure. All user-facing string values must be written in clear, professional English:
{{
    "summary": "A comprehensive executive summary of the meeting (3-5 paragraphs)",
    "domain": "The business domain of this meeting (e.g., engineering, sales, product, hr, finance, operations)",
    "duration_covered": "Approximate duration discussed",
    "participant_summary": "Brief note on participants and their roles if identifiable",
    "tone": "Overall tone of the meeting (e.g., collaborative, urgent, routine, brainstorming)"
}}"""

ACTION_ITEMS_PROMPT = """Extract all action items from this meeting transcript in clear, professional English. An action item is a specific task that someone needs to do after the meeting. Base action items on the transcript only. Use knowledge-base context only when it is provided and directly relevant; never create action items from context alone.

TRANSCRIPT:
{transcript}

{context_section}

Generate a JSON response with this exact structure. All user-facing string values must be written in clear, professional English:
{{
    "action_items": [
        {{
            "content": "Clear description of what needs to be done",
            "assignee_name": "Name of the person responsible (or null if unclear)",
            "priority": "low | medium | high | critical",
            "due_date_hint": "Any mentioned deadline or timeframe (or null)",
            "confidence": 0.0-1.0 (how confident you are this is a real action item)
        }}
    ]
}}

Be specific and actionable. Only include genuine tasks, not general discussion points. If the transcript contains no clear action items, return {{"action_items": []}}."""

DOMAIN_DETECTION_PROMPT = """Analyze this meeting transcript and determine the business domain. Use short English category labels only.

TRANSCRIPT (first 500 words):
{transcript_preview}

Generate a JSON response:
{{
    "domain": "primary domain (engineering, sales, product, hr, finance, operations, legal, marketing, customer_support, general)",
    "sub_domain": "more specific area if identifiable",
    "confidence": 0.0-1.0
}}"""

TRANSCRIPT_RECONCILIATION_PROMPT = """Create a cleaned transcript from the final raw transcript, using the live transcript only as a secondary reference.

RULES:
- Return exactly one cleaned item for each RAW_TRANSCRIPT item.
- Keep sequence_number unchanged.
- Keep speaker labels, timestamps, and meaning unchanged.
- Keep Hinglish/Roman Hindi as Hinglish/Roman Hindi. Do not translate it to English.
- Fix obvious transcription glitches, punctuation, casing, spacing, and duplicated filler caused by ASR.
- You may correct obvious phonetic/common-word ASR mistakes when the surrounding words make the intended word clear.
- Examples of allowed corrections: "parathi" or "pranthi" to "paratha" when the context is food; "affice" to "office"; "subha" to "subah".
- Do not replace a strange word with a new topic, name, time, task, or fact.
- Use LIVE_TRANSCRIPT only when it clearly confirms a word or phrase from the same part of the conversation.
- Do not add any new fact, task, name, time, topic, or sentence.
- Do not invent missing content.
- If a word is uncertain, keep the raw word as-is.
- If the raw line is empty or unclear, keep it unchanged.

RAW_TRANSCRIPT:
{raw_transcript}

LIVE_TRANSCRIPT:
{live_transcript}

Return valid JSON with this exact structure:
{{
    "utterances": [
        {{
            "sequence_number": 0,
            "cleaned_text": "cleaned transcript text for this same sequence"
        }}
    ]
}}"""


def build_summary_prompt(transcript: str, context: str = "") -> str:
    """Build the complete summary generation prompt."""
    context_section = f"RELEVANT CONTEXT FROM KNOWLEDGE BASE:\n{context}" if context else ""
    return SUMMARY_PROMPT.format(transcript=transcript, context_section=context_section)


def build_action_items_prompt(transcript: str, context: str = "") -> str:
    """Build the complete action items extraction prompt."""
    context_section = f"RELEVANT CONTEXT FROM KNOWLEDGE BASE:\n{context}" if context else ""
    return ACTION_ITEMS_PROMPT.format(transcript=transcript, context_section=context_section)


def build_domain_detection_prompt(transcript: str) -> str:
    """Build the domain detection prompt with truncated transcript."""
    preview = " ".join(transcript.split()[:500])
    return DOMAIN_DETECTION_PROMPT.format(transcript_preview=preview)


def build_transcript_reconciliation_prompt(raw_transcript: str, live_transcript: str = "") -> str:
    """Build transcript reconciliation prompt with raw final and live transcript references."""
    return TRANSCRIPT_RECONCILIATION_PROMPT.format(
        raw_transcript=raw_transcript,
        live_transcript=live_transcript or "No live transcript reference available.",
    )
