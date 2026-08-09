"""
Alignment and merge module.

Combines transcription and diarization results using word-level timestamps
to assign speakers to transcribed segments.
"""

import asyncio
from typing import List, Dict
import structlog

from src.stt.transcriber import TranscriptionResult
from src.stt.diarizer import DiarizationSegment

logger = structlog.get_logger(__name__)


class AlignedUtterance:
    """Merged utterance with speaker assignment."""
    def __init__(self, speaker: str, text: str, start: float, end: float,
                 confidence: float, words: list):
        self.speaker = speaker
        self.text = text
        self.start = start
        self.end = end
        self.confidence = confidence
        self.words = words


class Aligner:
    """Merges transcription with diarization for speaker-attributed transcript."""

    async def align(self, transcription: TranscriptionResult,
                    diarization: List[DiarizationSegment]) -> List[AlignedUtterance]:
        """
        Merge transcription segments with diarization speaker labels.

        For each transcription segment, finds the overlapping diarization
        segment and assigns the speaker with the maximum overlap.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None, self._align_sync, transcription, diarization
        )

    def _align_sync(self, transcription: TranscriptionResult,
                    diarization: List[DiarizationSegment]) -> List[AlignedUtterance]:
        """Synchronous alignment of transcription and diarization."""
        if not diarization:
            # No diarization results — assign all to SPEAKER_00
            return [
                AlignedUtterance(
                    speaker="SPEAKER_00", text=seg["text"],
                    start=seg["start"], end=seg["end"],
                    confidence=seg["confidence"], words=seg.get("words", []),
                )
                for seg in transcription.segments
            ]

        utterances = []
        for seg in transcription.segments:
            utterances.extend(self._split_segment_by_speaker(seg, diarization))

        # Merge consecutive segments from the same speaker
        merged = self._merge_consecutive(utterances)
        merged = self._collapse_short_singleton_speakers(merged)
        return self._compact_speaker_labels(merged)

    def _find_speaker(self, start: float, end: float,
                      diarization: List[DiarizationSegment]) -> str:
        """Find the speaker with maximum overlap for a given time range."""
        max_overlap = 0.0
        best_speaker = "SPEAKER_UNKNOWN"
        best_duration = float("inf")

        for seg in diarization:
            overlap_start = max(start, seg.start)
            overlap_end = min(end, seg.end)
            overlap = max(0.0, overlap_end - overlap_start)
            duration = max(0.001, seg.end - seg.start)

            if (
                overlap > max_overlap + 1e-6
                or (abs(overlap - max_overlap) <= 1e-6 and duration < best_duration)
            ):
                max_overlap = overlap
                best_speaker = seg.speaker
                best_duration = duration

        return best_speaker

    def _overlapping_speakers(
        self,
        start: float,
        end: float,
        diarization: List[DiarizationSegment],
    ) -> Dict[str, float]:
        """Return overlap seconds by speaker for a time range."""
        overlaps: Dict[str, float] = {}
        for seg in diarization:
            overlap_start = max(start, seg.start)
            overlap_end = min(end, seg.end)
            overlap = max(0.0, overlap_end - overlap_start)
            if overlap > 0:
                overlaps[seg.speaker] = overlaps.get(seg.speaker, 0.0) + overlap
        return overlaps

    def _segment_words(self, seg: dict) -> list:
        """Return word timings, estimating them when Whisper has no word timestamps."""
        words = []
        for word in seg.get("words", []) or []:
            token = (word.get("word") or "").strip()
            if not token:
                continue
            start = word.get("start")
            end = word.get("end")
            if start is None or end is None or end <= start:
                continue
            words.append({
                "word": token,
                "start": float(start),
                "end": float(end),
                "probability": word.get("probability"),
            })
        if words:
            return words

        tokens = [token for token in (seg.get("text") or "").split() if token.strip()]
        if not tokens:
            return []

        start = float(seg["start"])
        end = float(seg["end"])
        duration = max(0.001, end - start)
        step = duration / len(tokens)
        return [
            {
                "word": token,
                "start": start + index * step,
                "end": start + (index + 1) * step,
                "probability": None,
            }
            for index, token in enumerate(tokens)
        ]

    def _split_segment_by_speaker(
        self,
        seg: dict,
        diarization: List[DiarizationSegment],
    ) -> List[AlignedUtterance]:
        """Split one transcription segment when it spans multiple speakers."""
        start = float(seg["start"])
        end = float(seg["end"])
        text = (seg.get("text") or "").strip()
        confidence = float(seg.get("confidence") or 0.0)
        if not text:
            return []

        overlaps = self._overlapping_speakers(start, end, diarization)
        if len(overlaps) <= 1:
            return [AlignedUtterance(
                speaker=self._find_speaker(start, end, diarization),
                text=text,
                start=start,
                end=end,
                confidence=confidence,
                words=seg.get("words", []),
            )]

        # If one speaker clearly owns the segment, keep it intact. Otherwise,
        # split words by diarization boundaries so question+answer blocks do not
        # get assigned to only one person.
        total_overlap = sum(overlaps.values())
        best_overlap = max(overlaps.values())
        if total_overlap > 0 and best_overlap / total_overlap >= 0.86:
            return [AlignedUtterance(
                speaker=self._find_speaker(start, end, diarization),
                text=text,
                start=start,
                end=end,
                confidence=confidence,
                words=seg.get("words", []),
            )]

        words = self._segment_words(seg)
        if not words:
            return [AlignedUtterance(
                speaker=self._find_speaker(start, end, diarization),
                text=text,
                start=start,
                end=end,
                confidence=confidence,
                words=[],
            )]

        grouped: List[AlignedUtterance] = []
        current_speaker = None
        current_words = []

        for word in words:
            speaker = self._find_speaker(word["start"], word["end"], diarization)
            if speaker == "SPEAKER_UNKNOWN":
                midpoint = (word["start"] + word["end"]) / 2
                speaker = self._find_speaker(midpoint - 0.05, midpoint + 0.05, diarization)
            if speaker == "SPEAKER_UNKNOWN":
                speaker = current_speaker or self._find_speaker(start, end, diarization)

            if current_speaker is not None and speaker != current_speaker:
                grouped.append(self._utterance_from_words(
                    current_speaker,
                    current_words,
                    confidence,
                ))
                current_words = []
            current_speaker = speaker
            current_words.append(word)

        if current_words:
            grouped.append(self._utterance_from_words(
                current_speaker,
                current_words,
                confidence,
            ))

        return [utterance for utterance in grouped if utterance.text.strip()]

    def _utterance_from_words(
        self,
        speaker: str,
        words: list,
        confidence: float,
    ) -> AlignedUtterance:
        """Build an utterance from consecutive word timing entries."""
        return AlignedUtterance(
            speaker=speaker,
            text=" ".join(word["word"].strip() for word in words).strip(),
            start=float(words[0]["start"]),
            end=float(words[-1]["end"]),
            confidence=confidence,
            words=words,
        )

    def _compact_speaker_labels(self, utterances: List[AlignedUtterance]) -> List[AlignedUtterance]:
        """Map diarizer cluster IDs to stable, gap-free labels for display."""
        speaker_map = {}
        next_index = 0
        for utt in utterances:
            if utt.speaker not in speaker_map:
                speaker_map[utt.speaker] = f"SPEAKER_{next_index:02d}"
                next_index += 1
            utt.speaker = speaker_map[utt.speaker]
        return utterances

    def _merge_consecutive(self, utterances: List[AlignedUtterance]) -> List[AlignedUtterance]:
        """Merge consecutive utterances from the same speaker."""
        if not utterances:
            return []

        merged = [utterances[0]]
        for utt in utterances[1:]:
            if utt.speaker == merged[-1].speaker and (utt.start - merged[-1].end) < 1.0:
                # Merge with previous
                merged[-1].text += " " + utt.text
                merged[-1].end = utt.end
                merged[-1].words.extend(utt.words)
                merged[-1].confidence = (merged[-1].confidence + utt.confidence) / 2
            else:
                merged.append(utt)

        return merged

    def _collapse_short_singleton_speakers(
        self,
        utterances: List[AlignedUtterance],
    ) -> List[AlignedUtterance]:
        """Relabel tiny one-off speaker clusters to reduce fake extra speakers."""
        if not utterances:
            return []

        stats: Dict[str, dict] = {}
        for utt in utterances:
            entry = stats.setdefault(utt.speaker, {"count": 0, "duration": 0.0})
            entry["count"] += 1
            entry["duration"] += max(0.0, utt.end - utt.start)

        if len(stats) <= 2:
            return utterances

        stable_speakers = {
            speaker
            for speaker, stat in stats.items()
            if stat["count"] > 1 or stat["duration"] >= 3.0
        }
        if len(stable_speakers) < 2:
            return utterances

        for index, utt in enumerate(utterances):
            stat = stats.get(utt.speaker, {})
            duration = max(0.0, utt.end - utt.start)
            if (
                utt.speaker in stable_speakers
                or stat.get("count", 0) != 1
                or duration > 2.25
                or len(utt.text.split()) > 7
            ):
                continue

            replacement = self._nearest_stable_speaker(index, utterances, stable_speakers)
            if replacement:
                utt.speaker = replacement

        return self._merge_consecutive(utterances)

    def _nearest_stable_speaker(
        self,
        index: int,
        utterances: List[AlignedUtterance],
        stable_speakers: set,
    ) -> str | None:
        """Find the closest neighboring stable speaker label."""
        current = utterances[index]
        candidates = []

        for left_index in range(index - 1, -1, -1):
            left = utterances[left_index]
            if left.speaker in stable_speakers:
                candidates.append((max(0.0, current.start - left.end), left.speaker))
                break

        for right_index in range(index + 1, len(utterances)):
            right = utterances[right_index]
            if right.speaker in stable_speakers:
                candidates.append((max(0.0, right.start - current.end), right.speaker))
                break

        if not candidates:
            return None
        candidates.sort(key=lambda item: item[0])
        return candidates[0][1]
