"""Voice Activity Detection using WebRTC VAD."""
import struct
from dataclasses import dataclass
from typing import Generator

import webrtcvad
import numpy as np


@dataclass
class SpeechSegment:
    start_ms: int
    end_ms: int
    audio_bytes: bytes


class VADProcessor:
    """Splits a raw PCM byte stream into speech segments using WebRTC VAD.

    Args:
        sample_rate: Must be one of 8000, 16000, 32000, 48000.
        aggressiveness: 0-3, higher is more aggressive filtering.
        frame_duration_ms: Frame duration in ms, one of 10, 20, 30.
        padding_duration_ms: Silence padding around speech segments.
    """

    def __init__(
        self,
        sample_rate: int = 16000,
        aggressiveness: int = 2,
        frame_duration_ms: int = 30,
        padding_duration_ms: int = 300,
    ) -> None:
        self.sample_rate = sample_rate
        self.frame_duration_ms = frame_duration_ms
        self.padding_duration_ms = padding_duration_ms
        self._vad = webrtcvad.Vad(aggressiveness)
        self._frame_bytes = int(sample_rate * frame_duration_ms / 1000) * 2  # 16-bit PCM

    def _frame_generator(self, audio: bytes) -> Generator[tuple[int, bytes], None, None]:
        offset = 0
        timestamp_ms = 0
        while offset + self._frame_bytes <= len(audio):
            yield timestamp_ms, audio[offset : offset + self._frame_bytes]
            offset += self._frame_bytes
            timestamp_ms += self.frame_duration_ms

    def process(self, audio_pcm: bytes) -> list[SpeechSegment]:
        """Returns list of speech segments detected in audio_pcm."""
        padding_frames = self.padding_duration_ms // self.frame_duration_ms
        ring_buffer: list[tuple[int, bytes, bool]] = []
        triggered = False
        voiced_frames: list[tuple[int, bytes]] = []
        segments: list[SpeechSegment] = []
        segment_start = 0

        for ts, frame in self._frame_generator(audio_pcm):
            is_speech = self._vad.is_speech(frame, self.sample_rate)
            ring_buffer.append((ts, frame, is_speech))
            if len(ring_buffer) > padding_frames:
                ring_buffer.pop(0)

            if not triggered:
                num_voiced = sum(1 for _, _, s in ring_buffer if s)
                if num_voiced > 0.9 * len(ring_buffer):
                    triggered = True
                    segment_start = ring_buffer[0][0]
                    voiced_frames.extend([(t, f) for t, f, _ in ring_buffer])
                    ring_buffer.clear()
            else:
                voiced_frames.append((ts, frame))
                num_unvoiced = sum(1 for _, _, s in ring_buffer if not s)
                if num_unvoiced > 0.9 * len(ring_buffer):
                    triggered = False
                    end_ts = ts + self.frame_duration_ms
                    segments.append(
                        SpeechSegment(
                            start_ms=segment_start,
                            end_ms=end_ts,
                            audio_bytes=b"".join(f for _, f in voiced_frames),
                        )
                    )
                    voiced_frames.clear()
                    ring_buffer.clear()

        if voiced_frames:
            end_ts = voiced_frames[-1][0] + self.frame_duration_ms
            segments.append(
                SpeechSegment(
                    start_ms=segment_start,
                    end_ms=end_ts,
                    audio_bytes=b"".join(f for _, f in voiced_frames),
                )
            )

        return segments
