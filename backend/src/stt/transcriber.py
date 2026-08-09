"""
Whisper transcription module.

Runs the configured local Whisper model for real-time transcription. Provides
an async wrapper for CPU or GPU inference.
"""

import asyncio
import re

import numpy as np
import structlog
from src.core.config import get_settings
from src.audio.vad import VADSegmenter

settings = get_settings()
logger = structlog.get_logger(__name__)

_faster_model = None
HALLUCINATION_PHRASES = {
    "i'm sorry",
    "i am sorry",
    "gracias",
    "nan",
    "na na",
    "nan nan",
    "you",
    "thank you",
    "thanks for watching",
    "thanks for choosing medibuddy",
    "i'm going to go to the bathroom",
}
REPEATED_CHUNK_RE = re.compile(r"([A-Za-z]{2,8})\1{2,}", re.IGNORECASE)
TRAILING_NOISE_PATTERNS = (
    re.compile(r"\bnumber\s+nahin\b\.?$", re.IGNORECASE),
)
MAX_WORDS_PER_SECOND = 7.0


def _audio_has_speech(audio: np.ndarray) -> bool:
    """Cheap silence/noise gate before Whisper to reduce hallucinations."""
    if audio.size == 0:
        return False

    rms = float(np.sqrt(np.mean(np.square(audio))))
    peak = float(np.max(np.abs(audio)))
    active_ratio = float(np.mean(np.abs(audio) > 0.015))
    return rms >= 0.008 and peak >= 0.04 and active_ratio >= 0.03


def _trim_silence(audio: np.ndarray, sample_rate: int) -> np.ndarray:
    """Remove leading/trailing silence while retaining a small speech pad."""
    if audio.size == 0:
        return audio

    frame_size = max(1, int(sample_rate * 0.02))
    frame_count = int(np.ceil(len(audio) / frame_size))
    padded = np.pad(audio, (0, frame_count * frame_size - len(audio)))
    frames = padded.reshape(frame_count, frame_size)
    frame_rms = np.sqrt(np.mean(np.square(frames), axis=1))
    threshold = max(0.006, float(np.percentile(frame_rms, 30)) * 2.5)
    active_frames = np.flatnonzero(frame_rms >= threshold)
    if active_frames.size == 0:
        return np.array([], dtype=np.float32)

    pad_frames = int(0.20 / 0.02)
    start_frame = max(0, int(active_frames[0]) - pad_frames)
    end_frame = min(frame_count, int(active_frames[-1]) + pad_frames + 1)
    return audio[start_frame * frame_size:min(len(audio), end_frame * frame_size)]


def _is_hallucination(text: str) -> bool:
    normalized = " ".join(text.lower().strip(" .,!?'\"").split())
    if not normalized:
        return True
    compact = re.sub(r"[^A-Za-z]", "", text)
    words = normalized.split()
    repeated_single_noise_word = len(set(words)) == 1 and words[0] in {"nan", "na"}
    return (
        normalized in HALLUCINATION_PHRASES
        or repeated_single_noise_word
        or bool(REPEATED_CHUNK_RE.search(compact))
    )


def _selected_language(language: str | None = None) -> str:
    """Pick the configured Whisper language unless a caller overrides it."""
    requested = (language or "").strip().lower()
    configured = (settings.whisper_language or "auto").strip().lower()
    if requested and requested != "auto":
        return requested
    return configured or "auto"


def _selected_task() -> str:
    task = (settings.whisper_task or "transcribe").strip().lower()
    if task not in {"transcribe", "translate"}:
        return "transcribe"
    return task


def _remove_repeated_phrases(text: str, max_words: int | None = None) -> str:
    """Collapse runaway repeated sentences and token sequences."""
    text = " ".join((text or "").split())
    if not text:
        return ""

    sentences = re.split(r"(?<=[.!?])\s+", text)
    unique_sentences = []
    previous = None
    for sentence in sentences:
        normalized = re.sub(r"\W+", " ", sentence.lower()).strip()
        if normalized and normalized != previous:
            unique_sentences.append(sentence.strip())
        previous = normalized

    tokens = _collapse_adjacent_duplicate_words(" ".join(unique_sentences).split())
    cleaned = []
    for token in tokens:
        cleaned.append(token)
        for size in range(1, min(8, len(cleaned) // 3) + 1):
            if (
                cleaned[-size:] == cleaned[-2 * size:-size]
                and cleaned[-size:] == cleaned[-3 * size:-2 * size]
            ):
                del cleaned[-size:]
                break

    if max_words is not None:
        cleaned = cleaned[:max_words]
    cleaned_text = " ".join(cleaned).strip()
    for pattern in TRAILING_NOISE_PATTERNS:
        cleaned_text = pattern.sub("", cleaned_text).strip(" ,.")
    return cleaned_text


def _normalize_token_for_repeat(token: str) -> str:
    """Normalize a token for duplicate detection without changing output text."""
    return re.sub(r"^\W+|\W+$", "", token).casefold()


def _collapse_adjacent_duplicate_words(tokens: list[str]) -> list[str]:
    """Collapse adjacent repeated ASR words and short repeated phrases."""
    if not tokens:
        return []

    collapsed: list[str] = []
    for token in tokens:
        normalized = _normalize_token_for_repeat(token)
        previous = _normalize_token_for_repeat(collapsed[-1]) if collapsed else ""
        if normalized and normalized == previous:
            continue
        collapsed.append(token)

    # Also collapse repeated short phrases, e.g. "office ke office ke".
    changed = True
    while changed:
        changed = False
        index = 0
        output: list[str] = []
        while index < len(collapsed):
            removed = False
            for size in range(min(4, (len(collapsed) - index) // 2), 1, -1):
                first = [_normalize_token_for_repeat(t) for t in collapsed[index:index + size]]
                second = [_normalize_token_for_repeat(t) for t in collapsed[index + size:index + (2 * size)]]
                if first and first == second:
                    output.extend(collapsed[index:index + size])
                    index += 2 * size
                    changed = True
                    removed = True
                    break
            if not removed:
                output.append(collapsed[index])
                index += 1
        collapsed = output

    return collapsed


def _get_faster_model():
    """Lazy-load the faster-whisper model singleton."""
    global _faster_model
    if _faster_model is None:
        from faster_whisper import WhisperModel
        logger.info("Loading Whisper model", model=settings.whisper_model,
                     device=settings.whisper_device, compute_type=settings.whisper_compute_type)
        _faster_model = WhisperModel(
            settings.whisper_model,
            device=settings.whisper_device,
            compute_type=settings.whisper_compute_type,
        )
        logger.info("Whisper model loaded successfully")
    return _faster_model


class TranscriptionResult:
    """Container for transcription output."""
    def __init__(self, text: str, segments: list, language: str, confidence: float):
        self.text = text
        self.segments = segments
        self.language = language
        self.confidence = confidence


class Transcriber:
    """Async whisper transcription service."""

    async def transcribe(self, audio: np.ndarray, language: str | None = None) -> TranscriptionResult:
        """
        Transcribe audio array using faster-whisper.

        Runs inference in a thread pool to avoid blocking the event loop.
        Returns structured transcription with segments and confidence scores.
        """
        selected_language = _selected_language(language)

        if not _audio_has_speech(audio):
            return TranscriptionResult(text="", segments=[], language=selected_language, confidence=0.0)

        audio = _trim_silence(audio, settings.audio_sample_rate)
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, self._transcribe_sync, audio, selected_language)
        return result

    async def transcribe_vad_chunks(
        self,
        audio: np.ndarray,
        language: str | None = None,
    ) -> TranscriptionResult:
        """
        Transcribe VAD cut/merge chunks and restore full-recording timestamps.

        This reduces Whisper hallucination/drift on long recordings by avoiding
        long silence/noise stretches and keeping ASR chunks phrase-sized.
        """
        selected_language = _selected_language(language)
        vad = VADSegmenter(sample_rate=settings.audio_sample_rate)
        chunks = vad.cut_and_merge(audio)

        if not chunks:
            return await self.transcribe(audio, selected_language)

        segments = []
        text_parts = []
        confidences = []
        detected_language = selected_language
        audio_duration = len(audio) / settings.audio_sample_rate

        for chunk in chunks:
            start_sample = max(0, int(chunk.start * settings.audio_sample_rate))
            end_sample = min(len(audio), int(chunk.end * settings.audio_sample_rate))
            if end_sample <= start_sample:
                continue

            result = await self.transcribe(audio[start_sample:end_sample], selected_language)
            if not result.segments:
                continue

            for segment in result.segments:
                shifted = self._offset_segment(segment, chunk.start, audio_duration)
                if not shifted["text"] or _is_hallucination(shifted["text"]):
                    continue
                segments.append(shifted)
                text_parts.append(shifted["text"])

            if result.confidence:
                confidences.append(result.confidence)
            if result.language and result.language != "auto":
                detected_language = result.language

        if not segments:
            return await self.transcribe(audio, selected_language)

        return TranscriptionResult(
            text=" ".join(text_parts),
            segments=segments,
            language=detected_language,
            confidence=float(np.mean(confidences)) if confidences else 0.0,
        )

    def _offset_segment(self, segment: dict, offset: float, audio_duration: float) -> dict:
        """Move a chunk-relative transcription segment to full-audio time."""
        shifted = {**segment}
        start = float(segment.get("start", 0.0) or 0.0) + offset
        end = float(segment.get("end", start) or start) + offset
        shifted["start"] = max(0.0, min(audio_duration, start))
        shifted["end"] = max(shifted["start"], min(audio_duration, end))
        shifted["text"] = _remove_repeated_phrases(segment.get("text", ""))

        words = []
        for word in segment.get("words", []) or []:
            token = (word.get("word") or "").strip()
            if not token:
                continue
            word_start = word.get("start")
            word_end = word.get("end")
            if word_start is None or word_end is None:
                continue
            words.append({
                **word,
                "word": token,
                "start": max(0.0, min(audio_duration, float(word_start) + offset)),
                "end": max(0.0, min(audio_duration, float(word_end) + offset)),
            })
        shifted["words"] = words
        return shifted

    async def transcribe_speaker_turns(
        self,
        audio: np.ndarray,
        diarization: list,
        language: str | None = None,
    ) -> TranscriptionResult:
        """Transcribe meaningful diarization turns when Whisper returns one block."""
        segments = []
        text_parts = []
        confidences = []
        selected_language = _selected_language(language)
        detected_language = selected_language
        sample_rate = settings.audio_sample_rate

        turns = sorted(diarization, key=lambda item: (item.start, item.end))
        audio_duration = len(audio) / sample_rate

        for index, turn in enumerate(turns):
            duration = turn.end - turn.start
            if duration < 0.45:
                continue

            start = max(0.0, turn.start - 0.08)
            end = min(audio_duration, turn.end + 0.16)

            if index > 0:
                previous = turns[index - 1]
                boundary = (
                    (previous.end + turn.start) / 2
                    if previous.end > turn.start
                    else previous.end
                )
                start = max(start, boundary)

            if index + 1 < len(turns):
                following = turns[index + 1]
                boundary = (
                    (turn.end + following.start) / 2
                    if turn.end > following.start
                    else following.start
                )
                end = min(end, boundary)

            start_sample = int(start * sample_rate)
            end_sample = int(end * sample_rate)
            if end_sample <= start_sample:
                continue

            result = await self.transcribe(
                audio[start_sample:end_sample],
                selected_language,
            )
            text = _remove_repeated_phrases(
                result.text,
                max_words=max(12, int(duration * MAX_WORDS_PER_SECOND)),
            )
            if not text or _is_hallucination(text):
                continue

            segments.append({
                "start": float(turn.start),
                "end": float(turn.end),
                "text": text,
                "confidence": result.confidence,
                "words": [],
            })
            text_parts.append(text)
            if result.confidence:
                confidences.append(result.confidence)
            if result.language and result.language != "auto":
                detected_language = result.language

        return TranscriptionResult(
            text=" ".join(text_parts),
            segments=segments,
            language=detected_language,
            confidence=float(np.mean(confidences)) if confidences else 0.0,
        )

    def _transcribe_sync(self, audio: np.ndarray, language: str) -> TranscriptionResult:
        """Synchronous transcription using the bundled faster-whisper model."""
        if not _audio_has_speech(audio):
            return TranscriptionResult(text="", segments=[], language=language, confidence=0.0)

        return self._transcribe_with_faster_whisper(audio, language)

    def _transcribe_with_faster_whisper(self, audio: np.ndarray, language: str) -> TranscriptionResult:
        """Synchronous transcription using faster-whisper."""
        model = _get_faster_model()
        selected_language = None if language == "auto" else language

        segments_gen, info = model.transcribe(
            audio,
            language=selected_language,
            task=_selected_task(),
            initial_prompt=settings.whisper_prompt or None,
            beam_size=3,
            best_of=3,
            patience=1.0,
            length_penalty=1.0,
            temperature=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
            compression_ratio_threshold=2.4,
            log_prob_threshold=-1.0,
            no_speech_threshold=0.6,
            word_timestamps=False,
            vad_filter=True,
            vad_parameters=dict(
                threshold=0.5,
                min_speech_duration_ms=250,
                max_speech_duration_s=float("inf"),
                min_silence_duration_ms=200,
                speech_pad_ms=30,
            ),
        )

        segments = []
        full_text_parts = []

        for segment in segments_gen:
            seg_data = {
                "start": segment.start,
                "end": segment.end,
                "text": segment.text.strip(),
                "confidence": segment.avg_logprob,
                "words": [],
            }
            if segment.words:
                for word in segment.words:
                    seg_data["words"].append({
                        "word": word.word,
                        "start": word.start,
                        "end": word.end,
                        "probability": word.probability,
                    })
            segments.append(seg_data)
            full_text_parts.append(segment.text.strip())

        full_text = " ".join(full_text_parts)
        avg_confidence = np.mean([s["confidence"] for s in segments]) if segments else 0.0

        return TranscriptionResult(
            text=full_text,
            segments=segments,
            language=info.language if info else language,
            confidence=float(avg_confidence),
        )

    async def transcribe_file(self, file_path: str, language: str | None = None) -> TranscriptionResult:
        """Transcribe an audio file from disk."""
        import soundfile as sf
        audio, sr = sf.read(file_path)
        if len(audio.shape) > 1:
            audio = np.mean(audio, axis=1)
        return await self.transcribe(audio.astype(np.float32), language)
