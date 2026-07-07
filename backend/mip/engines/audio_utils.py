"""Audio file loading — convert any supported format to mono PCM for diarization."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import structlog

log = structlog.get_logger(__name__)

DEFAULT_SAMPLE_RATE = 16000


def load_audio_pcm(file_path: Path, sample_rate: int = DEFAULT_SAMPLE_RATE) -> tuple[bytes, float]:
    """Load audio file and return (mono PCM int16 bytes, duration_seconds)."""
    try:
        import librosa
        y, _sr = librosa.load(str(file_path), sr=sample_rate, mono=True)
        duration = len(y) / sample_rate if len(y) else 0.0
        pcm = (y * 32768.0).clip(-32768, 32767).astype(np.int16).tobytes()
        return pcm, duration
    except Exception as exc:
        log.warning("audio_utils.librosa_failed", error=str(exc), path=str(file_path))
        from pydub import AudioSegment
        audio = AudioSegment.from_file(str(file_path))
        audio = audio.set_channels(1).set_frame_rate(sample_rate)
        duration = len(audio) / 1000.0
        return audio.raw_data, duration
