"""
Audio processing worker.

Background jobs for processing audio chunks and full recordings
through the STT + diarization pipeline.
"""

import asyncio
from pathlib import Path
from types import SimpleNamespace
import structlog
from src.audio.processor import AudioProcessor
from src.stt.transcriber import Transcriber
from src.stt.diarizer import Diarizer, has_heavy_overlap
from src.stt.aligner import Aligner
from src.llm.extractor import LLMExtractor
from src.services.transcript_formatter import (
    format_live_segments_for_reconciliation,
    format_utterances_for_reconciliation,
)

logger = structlog.get_logger(__name__)


def _load_mono_audio(file_path: str, target_sample_rate: int):
    """Load audio as mono float32 and resample to the target rate."""
    import soundfile as sf
    import numpy as np

    audio, sample_rate = sf.read(file_path)
    if len(audio.shape) > 1:
        audio = np.mean(audio, axis=1)
    audio = audio.astype(np.float32)

    if sample_rate == target_sample_rate:
        return audio, sample_rate

    try:
        import librosa

        return (
            librosa.resample(
                audio,
                orig_sr=sample_rate,
                target_sr=target_sample_rate,
                res_type="kaiser_fast",
            ).astype(np.float32),
            target_sample_rate,
        )
    except Exception:
        duration = len(audio) / sample_rate
        target_length = int(duration * target_sample_rate)
        indices = np.linspace(0, len(audio) - 1, target_length)
        return (
            np.interp(indices, np.arange(len(audio)), audio).astype(np.float32),
            target_sample_rate,
        )


async def process_audio_chunk(ctx, meeting_id: str, chunk_data: bytes):
    """Process a single audio chunk — denoise and prepare for transcription."""
    processor = AudioProcessor(meeting_id)
    audio = await processor.process_chunk(chunk_data)
    if audio is not None:
        chunk_path = processor.save_chunk_to_disk(audio)
        await logger.ainfo("Audio chunk processed", meeting_id=meeting_id, path=chunk_path)
    return {"meeting_id": meeting_id, "status": "processed"}


async def process_full_recording(
    ctx,
    meeting_id: str,
    audio_path: str,
    org_id: str,
    live_transcript_segments: list[dict] | None = None,
):
    """
    Process a complete meeting recording through the full AI pipeline.

    Runs transcription and diarization in PARALLEL, then aligns results.
    """
    await logger.ainfo("Starting full recording processing", meeting_id=meeting_id)

    transcriber = Transcriber()
    diarizer = Diarizer()
    aligner = Aligner()

    from src.core.database import async_session_factory
    from src.repositories.utterance_repository import UtteranceRepository
    from src.repositories.meeting_repository import MeetingRepository
    from uuid import UUID

    enhanced_audio_path = str(Path(audio_path).with_name("full_recording_enhanced.wav"))
    if not Path(enhanced_audio_path).exists():
        try:
            enhanced_audio_path = AudioProcessor(meeting_id).save_enhanced_recording(audio_path)
        except Exception as exc:
            await logger.awarning(
                "Audio enhancement failed; using raw recording for transcription",
                meeting_id=meeting_id,
                error=str(exc),
            )
    transcription_audio_path = enhanced_audio_path if Path(enhanced_audio_path).exists() else audio_path
    from src.core.config import get_settings

    target_sample_rate = get_settings().audio_sample_rate
    transcription_audio, _ = _load_mono_audio(transcription_audio_path, target_sample_rate)

    # Run transcription and diarization in PARALLEL. Whisper gets the enhanced
    # copy; diarization keeps raw audio so speaker characteristics are preserved.
    transcription_result, diarization_result = await asyncio.gather(
        transcriber.transcribe_vad_chunks(transcription_audio),
        diarizer.diarize_file(audio_path),
    )
    unique_speakers = {segment.speaker for segment in diarization_result}
    if (
        len(unique_speakers) > 1
        and not has_heavy_overlap(diarization_result)
    ):
        speaker_turn_result = await transcriber.transcribe_speaker_turns(
            transcription_audio,
            diarization_result,
        )
        if speaker_turn_result.segments:
            transcription_result = speaker_turn_result

    # Align and merge results
    aligned_utterances = await aligner.align(transcription_result, diarization_result)

    raw_records = [
        {
            "meeting_id": UUID(meeting_id),
            "speaker_id": utt.speaker,
            "text": utt.text,
            "raw_text": utt.text,
            "start_time": utt.start,
            "end_time": utt.end,
            "confidence": utt.confidence,
            "sequence_number": i,
            "word_count": len(utt.text.split()),
        }
        for i, utt in enumerate(aligned_utterances)
    ]

    cleaned_by_sequence: dict[int, str] = {}
    if raw_records:
        try:
            extractor = LLMExtractor()
            batch_size = 12
            live_segments = live_transcript_segments or []

            for start_index in range(0, len(raw_records), batch_size):
                batch = raw_records[start_index:start_index + batch_size]
                batch_start = min(float(record["start_time"]) for record in batch)
                batch_end = max(float(record["end_time"]) for record in batch)
                live_reference_segments = [
                    segment for segment in live_segments
                    if float(segment.get("end_time") or 0.0) >= batch_start - 2.0
                    and float(segment.get("start_time") or 0.0) <= batch_end + 2.0
                ]
                raw_reference = format_utterances_for_reconciliation(
                    [SimpleNamespace(**record) for record in batch]
                )
                live_reference = format_live_segments_for_reconciliation(live_reference_segments)
                cleaned_items = await extractor.reconcile_transcript(
                    raw_reference,
                    live_reference,
                )
                for item in cleaned_items:
                    cleaned_text = str(item.get("cleaned_text") or "").strip()
                    if cleaned_text:
                        cleaned_by_sequence[int(item["sequence_number"])] = cleaned_text
        except Exception as exc:
            await logger.awarning(
                "Transcript reconciliation failed; keeping raw transcript",
                meeting_id=meeting_id,
                error=str(exc),
            )

    for record in raw_records:
        sequence_number = record["sequence_number"]
        cleaned_text = cleaned_by_sequence.get(sequence_number)
        if cleaned_text:
            record["cleaned_text"] = cleaned_text
            record["cleaning_status"] = "cleaned"
        else:
            record["cleaned_text"] = record["raw_text"]
            record["cleaning_status"] = "raw"

    # Store utterances in database
    async with async_session_factory() as session:
        utterance_repo = UtteranceRepository(session)
        meeting_repo = MeetingRepository(session)

        for record in raw_records:
            await utterance_repo.create(**record)

        await meeting_repo.update_status(UUID(meeting_id), "completed")
        await session.commit()

    await logger.ainfo("Recording processing complete",
                        meeting_id=meeting_id,
                        utterance_count=len(aligned_utterances))

    redis = ctx.get("redis")
    if redis is not None and aligned_utterances:
        from src.core.config import get_settings

        settings = get_settings()
        await redis.enqueue_job(
            "generate_summary",
            meeting_id,
            org_id,
            "executive",
            False,
            _queue_name=settings.arq_queue_name,
        )
        await redis.enqueue_job(
            "extract_action_items",
            meeting_id,
            org_id,
            _queue_name=settings.arq_queue_name,
        )
        await logger.ainfo(
            "Meeting intelligence jobs queued",
            meeting_id=meeting_id,
            summary=True,
            action_items=True,
        )

    return {
        "meeting_id": meeting_id,
        "utterance_count": len(aligned_utterances),
        "status": "completed",
    }
