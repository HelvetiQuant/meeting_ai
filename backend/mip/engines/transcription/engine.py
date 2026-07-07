"""Transcription Engine — dual Whisper strategy.

Model 1 (cloud):  OpenAI Whisper API  (whisper-1) — fast, accurate, requires internet
Model 2 (local):  openai-whisper lib  (configurable size) — offline, private, no cost

Backend selection via TRANSCRIPTION_BACKEND env var:
  - "openai_api"    → always use OpenAI API
  - "local_whisper" → always use local model
  - "auto"          → try OpenAI API first; fall back to local on error/no key
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import structlog

from mip.core.config import settings

log = structlog.get_logger(__name__)

_LOCAL_MODEL_CACHE: dict[str, object] = {}


# ── Data classes ──────────────────────────────────────────────────────────────

@dataclass
class TranscriptWord:
    word: str
    start: float
    end: float
    probability: float


@dataclass
class TranscriptSegment:
    text: str
    start: float
    end: float
    speaker_label: Optional[str]
    confidence: float
    language: str
    words: list[TranscriptWord] = field(default_factory=list)


@dataclass
class TranscriptionResult:
    segments: list[TranscriptSegment]
    language: str
    full_text: str
    duration: float
    backend_used: str = "unknown"


# ── Public API ────────────────────────────────────────────────────────────────

async def transcribe_file(
    file_path: Path,
    language: Optional[str] = None,
    backend: Optional[str] = None,
) -> TranscriptionResult:
    """Transcribe audio file using the configured or specified backend.

    Args:
        file_path: Path to audio file (wav, mp3, m4a, ogg, …)
        language:  ISO-639-1 language code hint (e.g. "it", "en")
        backend:   Override TRANSCRIPTION_BACKEND for this call.
                   One of: "openai_api" | "local_whisper" | "auto"
    """
    mode = backend or settings.TRANSCRIPTION_BACKEND

    if mode == "openai_api":
        return await _transcribe_openai_api(file_path, language)

    if mode == "local_whisper":
        return await _transcribe_local_whisper(file_path, language)

    # "auto" — try cloud first, fall back to local
    if settings.OPENAI_API_KEY:
        try:
            return await _transcribe_openai_api(file_path, language)
        except Exception as exc:
            log.warning("transcription.openai_api_failed_falling_back", error=str(exc))

    return await _transcribe_local_whisper(file_path, language)


# ── Backend: OpenAI Whisper API (Model 1) ─────────────────────────────────────

async def _transcribe_openai_api(file_path: Path, language: Optional[str]) -> TranscriptionResult:
    from openai import AsyncOpenAI
    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)

    with open(file_path, "rb") as f:
        kwargs: dict = {
            "file": (file_path.name, f, _mime_for(file_path)),
            "model": settings.OPENAI_WHISPER_API_MODEL,
            "response_format": "verbose_json",
            "timestamp_granularities": ["segment", "word"],
        }
        if language:
            kwargs["language"] = language

        response = await client.audio.transcriptions.create(**kwargs)

    segments = [
        TranscriptSegment(
            text=seg["text"].strip(),
            start=seg["start"],
            end=seg["end"],
            speaker_label=None,
            confidence=_logprob_to_confidence(seg.get("avg_logprob", -0.5)),
            language=response.language or language or "en",
            words=[
                TranscriptWord(
                    word=w["word"],
                    start=w["start"],
                    end=w["end"],
                    probability=w.get("probability", 1.0),
                )
                for w in seg.get("words", [])
            ],
        )
        for seg in (response.segments or [])
    ]

    log.info("transcription.openai_api_done", segments=len(segments), model=settings.OPENAI_WHISPER_API_MODEL)
    return TranscriptionResult(
        segments=segments,
        language=response.language or language or "en",
        full_text=response.text,
        duration=segments[-1].end if segments else 0.0,
        backend_used=f"openai_api:{settings.OPENAI_WHISPER_API_MODEL}",
    )


# ── Backend: Local Whisper (Model 2) ──────────────────────────────────────────

async def _transcribe_local_whisper(file_path: Path, language: Optional[str]) -> TranscriptionResult:
    import asyncio
    loop = asyncio.get_event_loop()
    # Run CPU-bound whisper in thread pool to avoid blocking the event loop
    result = await loop.run_in_executor(None, _run_local_whisper_sync, file_path, language)
    return result


def _run_local_whisper_sync(file_path: Path, language: Optional[str]) -> TranscriptionResult:
    model = _load_local_whisper(settings.LOCAL_WHISPER_MODEL)
    options: dict = {"word_timestamps": True, "verbose": False}
    if language:
        options["language"] = language

    result = model.transcribe(str(file_path), **options)

    segments: list[TranscriptSegment] = []
    for seg in result.get("segments", []):
        words = [
            TranscriptWord(
                word=w["word"],
                start=w["start"],
                end=w["end"],
                probability=w.get("probability", 1.0),
            )
            for w in seg.get("words", [])
        ]
        segments.append(
            TranscriptSegment(
                text=seg["text"].strip(),
                start=seg["start"],
                end=seg["end"],
                speaker_label=None,
                confidence=_logprob_to_confidence(seg.get("avg_logprob", -0.5)),
                language=result.get("language", language or "en"),
                words=words,
            )
        )

    log.info("transcription.local_whisper_done", segments=len(segments), model=settings.LOCAL_WHISPER_MODEL)
    return TranscriptionResult(
        segments=segments,
        language=result.get("language", language or "en"),
        full_text=result.get("text", ""),
        duration=segments[-1].end if segments else 0.0,
        backend_used=f"local_whisper:{settings.LOCAL_WHISPER_MODEL}",
    )


def _load_local_whisper(model_size: str):
    if model_size in _LOCAL_MODEL_CACHE:
        return _LOCAL_MODEL_CACHE[model_size]
    import whisper
    model = whisper.load_model(model_size)
    _LOCAL_MODEL_CACHE[model_size] = model
    log.info("transcription.local_model_loaded", model=model_size)
    return model


# ── Helpers ───────────────────────────────────────────────────────────────────

def _logprob_to_confidence(avg_logprob: float) -> float:
    """Convert Whisper avg_logprob (negative float) to 0-1 confidence."""
    import math
    return float(max(0.0, min(1.0, math.exp(avg_logprob))))


def _mime_for(path: Path) -> str:
    ext = path.suffix.lower()
    return {
        ".wav": "audio/wav",
        ".mp3": "audio/mpeg",
        ".m4a": "audio/mp4",
        ".ogg": "audio/ogg",
        ".flac": "audio/flac",
        ".webm": "audio/webm",
    }.get(ext, "audio/wav")


def merge_diarization_with_transcript(
    transcript: TranscriptionResult,
    diarization_segments: list,
) -> TranscriptionResult:
    """Assign speaker labels to transcript segments based on max overlap with diarization."""
    for tseg in transcript.segments:
        best_label: Optional[str] = None
        best_overlap = 0.0
        for dseg in diarization_segments:
            overlap = min(tseg.end, dseg.end) - max(tseg.start, dseg.start)
            if overlap > best_overlap:
                best_overlap = overlap
                best_label = dseg.speaker_label
        tseg.speaker_label = best_label
    return transcript
