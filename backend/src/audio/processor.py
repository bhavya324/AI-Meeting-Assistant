"""
Audio processor module.

Handles audio chunk reception, buffering, resampling to 16kHz mono WAV,
and conservative speech enhancement for Whisper transcription.
"""

import io
import os
import uuid
from typing import Optional

import numpy as np
import soundfile as sf
import noisereduce as nr
import structlog

from src.core.config import get_settings

settings = get_settings()
logger = structlog.get_logger(__name__)


class AudioProcessor:
    """Processes raw audio chunks: resamples, denoises, and manages files."""

    def __init__(self, meeting_id: str) -> None:
        self.meeting_id = meeting_id
        self.target_sr = settings.audio_sample_rate
        self.audio_dir = os.path.join(settings.audio_dir, meeting_id)
        os.makedirs(self.audio_dir, exist_ok=True)
        self.chunk_buffer: list[np.ndarray] = []
        self.recording_buffer: list[np.ndarray] = []
        self.chunk_count = 0

    async def process_chunk(self, raw_audio: bytes) -> Optional[np.ndarray]:
        """
        Process a single audio chunk from WebSocket.

        Steps:
        1. Decode raw audio bytes to numpy array
        2. Resample to 16kHz if needed
        3. Convert to mono if stereo
        4. Apply noise reduction
        5. Buffer for batch processing

        Returns the processed audio array, or None if chunk is empty.
        """
        try:
            audio_data, sample_rate = sf.read(io.BytesIO(raw_audio))

            if audio_data.size == 0:
                return None

            audio_data = self._to_mono_float32(audio_data)
            # Resample to target rate if needed
            if sample_rate != self.target_sr:
                audio_data = self._resample(audio_data, sample_rate, self.target_sr)

            audio_data = self._sanitize_audio(audio_data)

            self.chunk_buffer.append(audio_data)
            self.recording_buffer.append(audio_data)
            self.chunk_count += 1

            await logger.adebug("Processed audio chunk",
                                meeting_id=self.meeting_id,
                                chunk_num=self.chunk_count,
                                duration_sec=len(audio_data) / self.target_sr)

            return audio_data

        except Exception as e:
            await logger.aerror("Audio processing failed",
                                meeting_id=self.meeting_id, error=str(e))
            return None

    def _to_mono_float32(self, audio: np.ndarray) -> np.ndarray:
        """Convert decoded audio to mono float32 without changing loudness."""
        if len(audio.shape) > 1:
            audio = np.mean(audio, axis=1)
        return audio.astype(np.float32)

    def _resample(self, audio: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
        """Resample audio to target sample rate using a speech-safe resampler."""
        if orig_sr == target_sr:
            return audio
        try:
            import librosa

            return librosa.resample(
                audio.astype(np.float32),
                orig_sr=orig_sr,
                target_sr=target_sr,
                res_type="kaiser_fast",
            ).astype(np.float32)
        except Exception:
            duration = len(audio) / orig_sr
            target_length = int(duration * target_sr)
            indices = np.linspace(0, len(audio) - 1, target_length)
            return np.interp(indices, np.arange(len(audio)), audio).astype(np.float32)

    def _sanitize_audio(self, audio: np.ndarray) -> np.ndarray:
        """Remove invalid samples, DC offset, and unsafe peaks."""
        if audio.size == 0:
            return audio.astype(np.float32)

        audio = np.nan_to_num(
            audio.astype(np.float32),
            nan=0.0,
            posinf=0.0,
            neginf=0.0,
        )
        audio = np.clip(audio, -1.0, 1.0)

        # Laptop microphones often add a small DC offset. Removing it improves
        # noise estimation without changing timing or speaker boundaries.
        audio = audio - float(np.mean(audio))

        peak = float(np.max(np.abs(audio))) if audio.size else 0.0
        if peak > 0.99:
            audio = audio / peak * 0.98
        return audio.astype(np.float32)

    def _has_speech_energy(self, audio: np.ndarray) -> bool:
        """Avoid running speech enhancement on pure silence/noise."""
        if audio.size == 0:
            return False
        rms = float(np.sqrt(np.mean(np.square(audio))))
        peak = float(np.max(np.abs(audio)))
        active_ratio = float(np.mean(np.abs(audio) > 0.012))
        return rms >= 0.0045 and peak >= 0.025 and active_ratio >= 0.015

    def _denoise(self, audio: np.ndarray, sr: int) -> np.ndarray:
        """Apply mild non-stationary spectral gating noise reduction."""
        try:
            if len(audio) / sr < 1.0 or not self._has_speech_energy(audio):
                return audio
            reduced = nr.reduce_noise(
                y=audio,
                sr=sr,
                stationary=False,
                prop_decrease=0.25,
                time_constant_s=1.0,
                n_fft=1024,
                hop_length=256,
            )
            # Keep a little original signal so spectral artifacts do not become
            # new ASR errors, especially with headphone microphones.
            enhanced = (0.85 * reduced.astype(np.float32)) + (0.15 * audio)
            return self._sanitize_audio(enhanced)
        except Exception:
            return audio

    def get_accumulated_audio(self, enhance: bool = True) -> Optional[np.ndarray]:
        """Get all buffered audio chunks concatenated."""
        if not self.chunk_buffer:
            return None
        audio = np.concatenate(self.chunk_buffer).astype(np.float32)
        return self._prepare_batch(audio, enhance=enhance)

    def _prepare_batch(self, audio: np.ndarray, enhance: bool = True) -> np.ndarray:
        """Prepare a complete batch while preserving timing."""
        audio = self._sanitize_audio(audio)
        if enhance:
            return self._denoise(audio, self.target_sr)
        return audio

    def save_chunk_to_disk(self, audio: np.ndarray, chunk_id: str = None) -> str:
        """Save a processed audio chunk to disk as WAV."""
        chunk_id = chunk_id or str(uuid.uuid4())
        file_path = os.path.join(self.audio_dir, f"chunk_{chunk_id}.wav")
        sf.write(file_path, audio, self.target_sr, subtype="PCM_16")
        return file_path

    def save_full_recording(self) -> Optional[str]:
        """Save the complete raw recording to disk."""
        if not self.recording_buffer:
            return None
        audio = self._prepare_batch(
            np.concatenate(self.recording_buffer).astype(np.float32),
            enhance=False,
        )
        raw_path = os.path.join(self.audio_dir, "full_recording.wav")
        sf.write(raw_path, audio, self.target_sr, subtype="PCM_16")
        return raw_path

    def save_enhanced_recording(self, source_path: str) -> str:
        """Create an enhanced copy for Whisper while preserving raw audio."""
        audio, sample_rate = sf.read(source_path)
        audio = self._to_mono_float32(audio)
        if sample_rate != self.target_sr:
            audio = self._resample(audio, sample_rate, self.target_sr)

        enhanced_path = os.path.join(os.path.dirname(source_path), "full_recording_enhanced.wav")
        sf.write(
            enhanced_path,
            self._prepare_batch(audio, enhance=True),
            self.target_sr,
            subtype="PCM_16",
        )
        return enhanced_path

    def clear_buffer(self, retain_duration_sec: float = 0.0) -> None:
        """Clear the live buffer, optionally keeping recent audio as overlap."""
        if retain_duration_sec <= 0 or not self.chunk_buffer:
            self.chunk_buffer.clear()
            self.chunk_count = 0
            return

        retain_samples = int(retain_duration_sec * self.target_sr)
        audio = np.concatenate(self.chunk_buffer).astype(np.float32)
        if audio.size <= retain_samples:
            self.chunk_buffer = [audio]
        else:
            self.chunk_buffer = [audio[-retain_samples:]]
        self.chunk_count = 0

    def get_buffer_duration(self) -> float:
        """Get total duration of buffered audio in seconds."""
        if not self.chunk_buffer:
            return 0.0
        total_samples = sum(len(chunk) for chunk in self.chunk_buffer)
        return total_samples / self.target_sr
