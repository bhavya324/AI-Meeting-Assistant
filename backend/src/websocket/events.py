"""
WebSocket event type definitions.

Enumerates all event types used in WebSocket communication
between the frontend and backend.
"""

from enum import Enum


class WSEventType(str, Enum):
    """WebSocket event types for client-server communication."""
    # Client → Server
    AUDIO_CHUNK = "audio_chunk"
    START_RECORDING = "start_recording"
    STOP_RECORDING = "stop_recording"
    JOIN_MEETING = "join_meeting"
    LEAVE_MEETING = "leave_meeting"

    # Server → Client
    TRANSCRIPT_UPDATE = "transcript_update"
    SPEAKER_UPDATE = "speaker_update"
    MEETING_STATUS = "meeting_status"
    PROCESSING_PROGRESS = "processing_progress"
    ERROR = "error"
    CONNECTED = "connected"
