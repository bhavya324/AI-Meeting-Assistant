"""Helpers for building transcript text for LLM tasks."""

from typing import Any, Iterable


def _display_speaker(utterance: Any) -> str:
    return getattr(utterance, "speaker_label", None) or getattr(utterance, "speaker_id", None) or "SPEAKER"


def _clean_line_text(text: str | None) -> str:
    return " ".join((text or "").split())


def utterance_text_for_intelligence(utterance: Any) -> str:
    """Prefer cleaned transcript text for summaries/tasks, falling back to raw."""
    return _clean_line_text(
        getattr(utterance, "cleaned_text", None)
        or getattr(utterance, "text", None)
        or getattr(utterance, "raw_text", None)
    )


def utterance_text_for_raw_reference(utterance: Any) -> str:
    """Use the untouched ASR text for transcript reconciliation input."""
    return _clean_line_text(
        getattr(utterance, "raw_text", None)
        or getattr(utterance, "text", None)
    )


def format_utterances_for_intelligence(utterances: Iterable[Any]) -> str:
    """Build speaker-prefixed transcript text for summary/action extraction."""
    lines = []
    for utterance in utterances:
        text = utterance_text_for_intelligence(utterance)
        if text:
            lines.append(f"[{_display_speaker(utterance)}]: {text}")
    return "\n".join(lines)


def format_utterances_for_reconciliation(utterances: Iterable[Any]) -> str:
    """Build sequence-numbered raw transcript text for transcript cleanup."""
    lines = []
    for utterance in utterances:
        text = utterance_text_for_raw_reference(utterance)
        if not text:
            continue
        start = getattr(utterance, "start_time", 0.0) or 0.0
        end = getattr(utterance, "end_time", start) or start
        lines.append(
            f"{getattr(utterance, 'sequence_number', 0)} | "
            f"{_display_speaker(utterance)} | "
            f"{start:.1f}s-{end:.1f}s | {text}"
        )
    return "\n".join(lines)


def format_live_segments_for_reconciliation(segments: list[dict] | None) -> str:
    """Build a compact live transcript reference from websocket updates."""
    if not segments:
        return ""

    lines = []
    for index, segment in enumerate(segments):
        text = _clean_line_text(segment.get("text"))
        if not text:
            continue
        speaker = segment.get("speaker") or "SPEAKER"
        start = float(segment.get("start_time") or 0.0)
        end = float(segment.get("end_time") or start)
        lines.append(f"{index} | {speaker} | {start:.1f}s-{end:.1f}s | {text}")
    return "\n".join(lines)
