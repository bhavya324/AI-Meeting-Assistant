"""
WebSocket route handlers.

Handles audio streaming WebSocket endpoint, processes incoming audio chunks,
and broadcasts real-time transcript updates to meeting participants.
"""

import json
import asyncio
import re
from datetime import datetime, timezone
from uuid import UUID
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
import structlog

from src.core.security import decode_token
from src.websocket.manager import manager
from src.websocket.events import WSEventType
from src.audio.processor import AudioProcessor
from src.core.database import async_session_factory
from src.core.config import get_settings
from src.core.redis import set_meeting_status
from src.repositories.meeting_repository import MeetingRepository
from src.stt.transcriber import Transcriber
from src.stt.diarizer import Diarizer, has_heavy_overlap
from src.stt.aligner import Aligner

logger = structlog.get_logger(__name__)
settings = get_settings()


def _normalize_live_text(text: str) -> str:
    """Normalize transcript text for duplicate checks across overlap batches."""
    return re.sub(r"\s+", " ", (text or "").strip().casefold())


def _is_duplicate_live_item(
    live_item: dict,
    existing_segments: list[dict],
    lookback: int = 12,
) -> bool:
    """Return True when overlap transcription repeats a recent utterance."""
    text = _normalize_live_text(live_item.get("text", ""))
    if not text:
        return True

    speaker = live_item.get("speaker")
    for previous in reversed(existing_segments[-lookback:]):
        previous_text = _normalize_live_text(previous.get("text", ""))
        if not previous_text:
            continue
        if previous.get("speaker") != speaker:
            continue

        if previous_text == text:
            return True

        shorter, longer = sorted((text, previous_text), key=len)
        if len(shorter) >= 20 and shorter in longer:
            return True

    return False


def register_websocket_routes(app: FastAPI):
    """Register WebSocket endpoints on the FastAPI application."""

    @app.websocket("/ws/meeting/{meeting_id}")
    async def meeting_websocket(websocket: WebSocket, meeting_id: str,
                                 token: str = Query(None)):
        """
        WebSocket endpoint for real-time meeting audio and transcript streaming.

        Client sends audio chunks, server processes and broadcasts transcripts.
        """
        # Authenticate
        user_id = "anonymous"
        org_id = None
        meeting_org_id = None
        if token:
            try:
                payload = decode_token(token)
                user_id = payload.get("sub", "anonymous")
                org_id = payload.get("org_id")
                meeting_org_id = org_id
            except Exception:
                await websocket.close(code=4001, reason="Invalid token")
                return

        await manager.connect(websocket, meeting_id, user_id)

        # Send connection confirmation
        await websocket.send_json({
            "type": WSEventType.CONNECTED,
            "data": {"meeting_id": meeting_id, "user_id": user_id},
        })

        # Initialize audio processor for this meeting
        try:
            processor = AudioProcessor(meeting_id)
        except Exception as e:
            await logger.aerror("Failed to init AudioProcessor", error=str(e),
                                hint="Check AUDIO_DIR in .env — must be a writable local path")
            await websocket.send_json({"type": "error", "data": {"message": "Server storage error"}})
            await manager.disconnect(websocket, meeting_id, user_id)
            return
        transcriber = Transcriber()
        diarizer = Diarizer()
        aligner = Aligner()
        chunk_counter = 0
        processing_task = None
        live_transcript_segments: list[dict] = []
        total_audio_seconds = 0.0

        async def update_persisted_meeting_status(status: str) -> None:
            nonlocal meeting_org_id
            try:
                async with async_session_factory() as session:
                    meeting_repo = MeetingRepository(session)
                    meeting = await meeting_repo.get_by_id(UUID(meeting_id))
                    if meeting is None:
                        await logger.awarning(
                            "Meeting status update skipped; meeting not found",
                            meeting_id=meeting_id,
                            status=status,
                        )
                        return

                    meeting_org_id = str(meeting.org_id)
                    now = datetime.now(timezone.utc)
                    updates = {"status": status}
                    if status == "recording" and not meeting.started_at:
                        updates["started_at"] = now
                    elif status in {"processing", "completed", "failed"}:
                        updates["ended_at"] = now
                        if meeting.started_at:
                            updates["duration_seconds"] = int(
                                (now - meeting.started_at).total_seconds()
                            )

                    await meeting_repo.update_by_id(UUID(meeting_id), **updates)
                    await session.commit()
                    await set_meeting_status(meeting_id, status)
            except Exception as exc:
                await logger.aerror(
                    "Failed to persist meeting status",
                    meeting_id=meeting_id,
                    status=status,
                    error=str(exc),
                )

        async def send_event(event_type: str, data: dict) -> bool:
            try:
                await websocket.send_json({"type": event_type, "data": data})
                return True
            except RuntimeError as exc:
                await logger.awarning("WebSocket send skipped; connection already closed",
                                      meeting_id=meeting_id, error=str(exc))
                return False

        async def process_batch(
            transcription_audio,
            diarization_audio,
            source_chunk_count: int,
            batch_end_time: float,
        ) -> None:
            try:
                trans_result, diar_result = await asyncio.gather(
                    transcriber.transcribe(transcription_audio),
                    diarizer.diarize(diarization_audio),
                )
                unique_speakers = {segment.speaker for segment in diar_result}
                if (
                    len(unique_speakers) > 1
                    and len(trans_result.segments) <= 1
                    and not has_heavy_overlap(diar_result)
                ):
                    trans_result = await transcriber.transcribe_speaker_turns(
                        transcription_audio,
                        diar_result,
                    )

                aligned = await aligner.align(trans_result, diar_result)

                if not aligned:
                    await send_event(
                        WSEventType.PROCESSING_PROGRESS,
                        {
                            "stage": "no_speech",
                            "message": "No speech detected in this audio batch.",
                        },
                    )
                    return

                batch_duration = len(transcription_audio) / settings.audio_sample_rate
                batch_start_time = max(0.0, batch_end_time - batch_duration)
                for utt in aligned:
                    absolute_start = batch_start_time + utt.start
                    absolute_end = batch_start_time + utt.end
                    live_item = {
                        "speaker": utt.speaker,
                        "text": utt.text,
                        "start_time": absolute_start,
                        "end_time": absolute_end,
                        "confidence": utt.confidence,
                    }
                    if _is_duplicate_live_item(live_item, live_transcript_segments):
                        await logger.adebug(
                            "Skipped duplicate live transcript segment",
                            meeting_id=meeting_id,
                            speaker=utt.speaker,
                            text=utt.text,
                        )
                        continue

                    live_transcript_segments.append(live_item)
                    await manager.broadcast_to_meeting(meeting_id, {
                        "type": WSEventType.TRANSCRIPT_UPDATE,
                        "data": live_item,
                    })
            except Exception as e:
                await logger.aerror("Transcription error; continuing",
                                    meeting_id=meeting_id,
                                    chunk_count=source_chunk_count,
                                    error=str(e))
                await send_event(
                    WSEventType.ERROR,
                    {
                        "message": "Transcription failed. Check backend logs for model/audio errors.",
                        "detail": str(e),
                    },
                )

        try:
            while True:
                data = await websocket.receive()

                if data.get("type") == "websocket.disconnect":
                    raise WebSocketDisconnect

                if "bytes" in data:
                    # Audio chunk received
                    chunk_counter += 1
                    audio = await processor.process_chunk(data["bytes"])
                    if audio is not None:
                        total_audio_seconds += len(audio) / settings.audio_sample_rate

                    if chunk_counter == 1 or chunk_counter % 10 == 0:
                        sent = await send_event(
                            WSEventType.PROCESSING_PROGRESS,
                            {
                                "stage": "audio_received",
                                "chunk_count": chunk_counter,
                                "buffer_seconds": round(processor.get_buffer_duration(), 1),
                            },
                        )
                        if not sent:
                            raise WebSocketDisconnect

                    if (
                        audio is not None
                        and processor.get_buffer_duration() >= settings.live_transcription_batch_sec
                        and (processing_task is None or processing_task.done())
                    ):
                        transcription_audio = processor.get_accumulated_audio(enhance=True)
                        diarization_audio = processor.get_accumulated_audio(enhance=False)
                        processor.clear_buffer(settings.live_transcription_overlap_sec)

                        sent = await send_event(
                            WSEventType.PROCESSING_PROGRESS,
                            {
                                "stage": "transcribing",
                                "chunk_count": chunk_counter,
                                "batch_seconds": settings.live_transcription_batch_sec,
                                "overlap_seconds": settings.live_transcription_overlap_sec,
                            },
                        )
                        if not sent:
                            raise WebSocketDisconnect

                        processing_task = asyncio.create_task(
                            process_batch(
                                transcription_audio,
                                diarization_audio,
                                chunk_counter,
                                total_audio_seconds,
                            )
                        )

                elif "text" in data:
                    # Control message
                    try:
                        message = json.loads(data["text"])
                        event_type = message.get("type")

                        if event_type == WSEventType.START_RECORDING:
                            await update_persisted_meeting_status("recording")
                            await manager.broadcast_to_meeting(meeting_id, {
                                "type": WSEventType.MEETING_STATUS,
                                "data": {"status": "recording"},
                            })

                        elif event_type == WSEventType.STOP_RECORDING:
                            # Save and process remaining audio
                            recording_path = processor.save_full_recording()
                            await update_persisted_meeting_status("processing")
                            await manager.broadcast_to_meeting(meeting_id, {
                                "type": WSEventType.MEETING_STATUS,
                                "data": {"status": "processing"},
                            })

                            # Enqueue full processing job
                            job_org_id = org_id or meeting_org_id
                            if recording_path and job_org_id:
                                from src.core.redis import get_redis
                                from arq.connections import ArqRedis
                                redis = get_redis()
                                arq_redis = ArqRedis(redis.connection_pool)
                                await arq_redis.enqueue_job(
                                    "process_full_recording",
                                    meeting_id, recording_path, job_org_id,
                                    live_transcript_segments,
                                    _queue_name=settings.arq_queue_name,
                                )
                            elif not recording_path:
                                await logger.awarning(
                                    "Recording stop received but no audio was saved",
                                    meeting_id=meeting_id,
                                )
                            else:
                                await logger.aerror(
                                    "Recording stop received without organization id; job not queued",
                                    meeting_id=meeting_id,
                                )

                    except json.JSONDecodeError:
                        pass

        except WebSocketDisconnect:
            if processing_task and not processing_task.done():
                processing_task.cancel()
            await manager.disconnect(websocket, meeting_id, user_id)
            await logger.ainfo("WebSocket client disconnected",
                                meeting_id=meeting_id, user_id=user_id)
        except Exception as e:
            if processing_task and not processing_task.done():
                processing_task.cancel()
            await logger.aerror("WebSocket error", meeting_id=meeting_id, error=str(e))
            await manager.disconnect(websocket, meeting_id, user_id)
