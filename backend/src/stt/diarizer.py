"""
Speaker diarization module.

Uses pyannote/speaker-diarization-3.1 for speaker segmentation.
Provides async wrapper for GPU inference.
"""

import asyncio
from typing import List, Dict
import numpy as np
import structlog
from src.core.config import get_settings

settings = get_settings()
logger = structlog.get_logger(__name__)

_pipeline = None
_pipeline_checked = False


def _get_pipeline():
    """Lazy-load the pyannote diarization pipeline singleton."""
    global _pipeline, _pipeline_checked
    if _pipeline_checked:
        return _pipeline

    _pipeline_checked = True
    if _pipeline is None:
        token = settings.huggingface_token or None
        if not token or token == "hf_your_token_here":
            logger.warning("No HuggingFace token set; diarization disabled.")
            return None

        try:
            from pyannote.audio import Pipeline
            logger.info("Loading diarization pipeline", model=settings.diarization_model)
            token = settings.huggingface_token or None
            if not token or token == "hf_your_token_here":
                logger.warning("No HuggingFace token set — diarization disabled. "
                               "Set HUGGINGFACE_TOKEN in .env and accept the model "
                               "terms at https://hf.co/pyannote/speaker-diarization-3.1")
                return None
            _pipeline = Pipeline.from_pretrained(
                settings.diarization_model,
                use_auth_token=token,
            )
            import torch
            if torch.cuda.is_available():
                _pipeline = _pipeline.to(torch.device("cuda"))
            logger.info("Diarization pipeline loaded successfully")
        except Exception as e:
            logger.warning("Diarization pipeline failed to load — speaker labels disabled",
                           error=str(e))
            return None
    return _pipeline


class DiarizationSegment:
    """A speaker segment with start/end time and speaker ID."""
    def __init__(self, start: float, end: float, speaker: str):
        self.start = start
        self.end = end
        self.speaker = speaker


def _overlap_seconds(left: DiarizationSegment, right: DiarizationSegment) -> float:
    return max(0.0, min(left.end, right.end) - max(left.start, right.start))


def clean_diarization_segments(
    segments: List[DiarizationSegment],
    min_duration: float = 0.35,
    duplicate_overlap_ratio: float = 0.86,
) -> List[DiarizationSegment]:
    """Drop tiny and true duplicate turns without erasing speaker changes."""
    meaningful = [
        segment for segment in segments
        if segment.end > segment.start and (segment.end - segment.start) >= min_duration
    ]
    if not meaningful:
        return []

    # Pyannote can emit overlapping labels. Only discard near-duplicates from
    # the same speaker; preserving different-speaker overlaps is important for
    # question/answer meetings where turn changes happen quickly.
    selected: List[DiarizationSegment] = []
    for candidate in sorted(meaningful, key=lambda item: item.end - item.start, reverse=True):
        duration = candidate.end - candidate.start
        if any(
            candidate.speaker == kept.speaker
            and _overlap_seconds(candidate, kept) / duration >= duplicate_overlap_ratio
            for kept in selected
        ):
            continue
        selected.append(candidate)

    selected.sort(key=lambda item: (item.start, item.end))
    merged: List[DiarizationSegment] = []
    for segment in selected:
        if (
            merged
            and segment.speaker == merged[-1].speaker
            and segment.start - merged[-1].end <= 0.35
        ):
            merged[-1].end = max(merged[-1].end, segment.end)
        else:
            merged.append(segment)

    return merged


def has_heavy_overlap(segments: List[DiarizationSegment]) -> bool:
    """Return true when diarization is too overlapped for turn-by-turn ASR."""
    if len(segments) < 2:
        return False
    ordered = sorted(segments, key=lambda item: (item.start, item.end))
    overlapped = 0.0
    total = sum(max(0.0, item.end - item.start) for item in ordered)
    for previous, current in zip(ordered, ordered[1:]):
        overlapped += max(0.0, previous.end - current.start)
    return total > 0 and overlapped / total > 0.20


class Diarizer:
    """Async speaker diarization service."""

    async def diarize(self, audio: np.ndarray, sample_rate: int = 16000,
                      num_speakers: int = None) -> List[DiarizationSegment]:
        """
        Perform speaker diarization on audio array.

        Runs pyannote pipeline in a thread pool for async compatibility.
        Returns a list of speaker segments with timestamps.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._diarize_sync, audio, sample_rate, num_speakers
        )

    def _diarize_sync(self, audio: np.ndarray, sample_rate: int,
                      num_speakers: int = None) -> List[DiarizationSegment]:
        """Synchronous diarization using pyannote."""
        pipeline = _get_pipeline()

        # If pipeline is unavailable (no HF token / gated model), skip diarization
        if pipeline is None:
            return []

        # pyannote expects a dict with "waveform" and "sample_rate"
        import torch
        audio_tensor = torch.tensor(audio).unsqueeze(0).float()
        input_data = {"waveform": audio_tensor, "sample_rate": sample_rate}

        kwargs = {}
        if num_speakers:
            kwargs["num_speakers"] = num_speakers

        diarization = pipeline(input_data, **kwargs)

        segments = []
        for turn, _, speaker in diarization.itertracks(yield_label=True):
            segments.append(DiarizationSegment(
                start=turn.start, end=turn.end, speaker=speaker,
            ))

        logger.info("Diarization complete",
                     num_segments=len(segments),
                     num_speakers=len(set(s.speaker for s in segments)))

        return clean_diarization_segments(segments)

    async def diarize_file(self, file_path: str, num_speakers: int = None) -> List[DiarizationSegment]:
        """Diarize an audio file from disk."""
        import soundfile as sf
        audio, sr = sf.read(file_path)
        if len(audio.shape) > 1:
            audio = np.mean(audio, axis=1)
        return await self.diarize(audio.astype(np.float32), sr, num_speakers)
