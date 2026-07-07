"""Speaker diarization using pyannote.audio pipeline."""
from __future__ import annotations

import io
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import structlog
import torch

log = structlog.get_logger(__name__)

_PIPELINE_CACHE: dict[str, object] = {}


@dataclass
class DiarizationSegment:
    start: float  # seconds
    end: float
    speaker_label: str  # local label e.g. "SPEAKER_00"
    audio_bytes: Optional[bytes] = None


def _load_pipeline(hf_token: Optional[str] = None):
    key = "pyannote_pipeline"
    if key in _PIPELINE_CACHE:
        return _PIPELINE_CACHE[key]

    from pyannote.audio import Pipeline
    pipeline = Pipeline.from_pretrained(
        "pyannote/speaker-diarization-3.1",
        use_auth_token=hf_token,
    )
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    pipeline.to(device)
    _PIPELINE_CACHE[key] = pipeline
    log.info("diarization.pipeline_loaded", device=str(device))
    return pipeline


def diarize_audio(
    audio_bytes: bytes,
    sample_rate: int = 16000,
    num_speakers: Optional[int] = None,
    hf_token: Optional[str] = None,
) -> list[DiarizationSegment]:
    """Run pyannote speaker diarization on raw PCM audio.

    Returns a list of DiarizationSegment with speaker labels.
    """
    import torchaudio
    from pyannote.audio.core.io import AudioFile

    pipeline = _load_pipeline(hf_token)

    audio_array = np.frombuffer(audio_bytes, dtype=np.int16).astype(np.float32) / 32768.0
    waveform = torch.from_numpy(audio_array).unsqueeze(0)

    audio_file = {"waveform": waveform, "sample_rate": sample_rate}
    kwargs: dict = {}
    if num_speakers:
        kwargs["num_speakers"] = num_speakers

    diarization = pipeline(audio_file, **kwargs)

    segments: list[DiarizationSegment] = []
    for turn, _, speaker in diarization.itertracks(yield_label=True):
        start_sample = int(turn.start * sample_rate)
        end_sample = int(turn.end * sample_rate)
        chunk_pcm = (audio_array[start_sample:end_sample] * 32768).astype(np.int16).tobytes()
        segments.append(
            DiarizationSegment(
                start=turn.start,
                end=turn.end,
                speaker_label=speaker,
                audio_bytes=chunk_pcm,
            )
        )

    log.debug("diarization.completed", num_segments=len(segments))
    return segments
