"""
Voice activity detection and cut/merge helpers.

This is a lightweight VAD inspired by WhisperX-style preprocessing: identify
speech regions, merge nearby speech, and split long recordings into ASR-sized
chunks before Whisper sees them.
"""

from dataclasses import dataclass
from typing import List

import numpy as np


@dataclass(frozen=True)
class SpeechSegment:
    """A speech region in seconds."""

    start: float
    end: float

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


class VADSegmenter:
    """Energy-based VAD with cut/merge behavior for meeting audio."""

    def __init__(
        self,
        sample_rate: int = 16000,
        frame_ms: int = 30,
        min_speech_sec: float = 0.35,
        min_silence_sec: float = 0.30,
        speech_pad_sec: float = 0.20,
        merge_gap_sec: float = 0.75,
        max_chunk_sec: float = 18.0,
        min_chunk_sec: float = 0.60,
    ) -> None:
        self.sample_rate = sample_rate
        self.frame_ms = frame_ms
        self.frame_size = max(1, int(sample_rate * frame_ms / 1000))
        self.min_speech_sec = min_speech_sec
        self.min_silence_sec = min_silence_sec
        self.speech_pad_sec = speech_pad_sec
        self.merge_gap_sec = merge_gap_sec
        self.max_chunk_sec = max_chunk_sec
        self.min_chunk_sec = min_chunk_sec

    def cut_and_merge(self, audio: np.ndarray) -> List[SpeechSegment]:
        """Return phrase-sized chunks containing likely speech."""
        speech = self.detect_speech(audio)
        merged = self._merge_close_segments(speech)
        return self._split_long_segments(merged)

    def detect_speech(self, audio: np.ndarray) -> List[SpeechSegment]:
        """Detect speech regions using adaptive frame energy."""
        if audio.size == 0:
            return []

        audio = np.nan_to_num(audio.astype(np.float32), nan=0.0, posinf=0.0, neginf=0.0)
        total_duration = len(audio) / self.sample_rate

        frame_count = int(np.ceil(len(audio) / self.frame_size))
        padded = np.pad(audio, (0, frame_count * self.frame_size - len(audio)))
        frames = padded.reshape(frame_count, self.frame_size)

        rms = np.sqrt(np.mean(np.square(frames), axis=1))
        peak = np.max(np.abs(frames), axis=1)
        noise_floor = float(np.percentile(rms, 25))
        speech_floor = float(np.percentile(rms, 80))

        # Adaptive threshold. The max values stop quiet laptop noise from being
        # treated as speech, while the min against speech_floor protects softer
        # headphone recordings.
        threshold = max(0.0045, noise_floor * 2.4)
        if speech_floor > 0:
            threshold = min(threshold, max(0.006, speech_floor * 0.45))

        speech_mask = (rms >= threshold) & (peak >= 0.018)
        speech_mask = self._smooth_mask(speech_mask)

        raw_segments = self._mask_to_segments(speech_mask, total_duration)
        padded_segments = [
            SpeechSegment(
                start=max(0.0, segment.start - self.speech_pad_sec),
                end=min(total_duration, segment.end + self.speech_pad_sec),
            )
            for segment in raw_segments
            if segment.duration >= self.min_speech_sec
        ]
        return self._merge_close_segments(padded_segments)

    def _smooth_mask(self, mask: np.ndarray) -> np.ndarray:
        """Bridge tiny gaps and remove tiny speech spikes."""
        if mask.size == 0:
            return mask

        smoothed = mask.copy()
        gap_frames = max(1, int(self.min_silence_sec / (self.frame_ms / 1000)))
        speech_frames = max(1, int(self.min_speech_sec / (self.frame_ms / 1000)))

        # Fill short gaps between speech islands.
        index = 0
        while index < len(smoothed):
            if smoothed[index]:
                index += 1
                continue
            gap_start = index
            while index < len(smoothed) and not smoothed[index]:
                index += 1
            gap_end = index
            if (
                gap_start > 0
                and gap_end < len(smoothed)
                and gap_end - gap_start <= gap_frames
            ):
                smoothed[gap_start:gap_end] = True

        # Drop very short speech spikes.
        index = 0
        while index < len(smoothed):
            if not smoothed[index]:
                index += 1
                continue
            speech_start = index
            while index < len(smoothed) and smoothed[index]:
                index += 1
            speech_end = index
            if speech_end - speech_start < speech_frames:
                smoothed[speech_start:speech_end] = False

        return smoothed

    def _mask_to_segments(self, mask: np.ndarray, total_duration: float) -> List[SpeechSegment]:
        """Convert frame-level speech mask to second-level segments."""
        segments: List[SpeechSegment] = []
        index = 0
        frame_sec = self.frame_ms / 1000

        while index < len(mask):
            if not mask[index]:
                index += 1
                continue
            start_frame = index
            while index < len(mask) and mask[index]:
                index += 1
            end_frame = index
            segments.append(
                SpeechSegment(
                    start=start_frame * frame_sec,
                    end=min(total_duration, end_frame * frame_sec),
                )
            )

        return segments

    def _merge_close_segments(self, segments: List[SpeechSegment]) -> List[SpeechSegment]:
        """Merge speech regions separated by short pauses."""
        if not segments:
            return []

        ordered = sorted(segments, key=lambda item: (item.start, item.end))
        merged = [ordered[0]]
        for segment in ordered[1:]:
            previous = merged[-1]
            if segment.start - previous.end <= self.merge_gap_sec:
                merged[-1] = SpeechSegment(previous.start, max(previous.end, segment.end))
            else:
                merged.append(segment)
        return [segment for segment in merged if segment.duration >= self.min_chunk_sec]

    def _split_long_segments(self, segments: List[SpeechSegment]) -> List[SpeechSegment]:
        """Split long continuous speech into Whisper-friendly chunks."""
        chunks: List[SpeechSegment] = []
        for segment in segments:
            if segment.duration <= self.max_chunk_sec:
                chunks.append(segment)
                continue

            start = segment.start
            while segment.end - start > self.max_chunk_sec:
                end = start + self.max_chunk_sec
                chunks.append(SpeechSegment(start, end))
                start = end
            if segment.end - start >= self.min_chunk_sec:
                chunks.append(SpeechSegment(start, segment.end))

        return chunks
