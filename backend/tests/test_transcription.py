"""Transcription engine unit tests (no external API calls)."""
import math
import pytest
from mip.engines.transcription.engine import (
    _logprob_to_confidence,
    _mime_for,
    merge_diarization_with_transcript,
    TranscriptionResult,
    TranscriptSegment,
)
from pathlib import Path


def test_logprob_to_confidence_perfect():
    assert _logprob_to_confidence(0.0) == pytest.approx(1.0, abs=0.01)


def test_logprob_to_confidence_poor():
    val = _logprob_to_confidence(-5.0)
    assert 0.0 <= val <= 0.1


def test_logprob_to_confidence_clamp():
    assert _logprob_to_confidence(-100.0) == 0.0


def test_mime_for():
    assert _mime_for(Path("audio.wav")) == "audio/wav"
    assert _mime_for(Path("audio.mp3")) == "audio/mpeg"
    assert _mime_for(Path("audio.m4a")) == "audio/mp4"
    assert _mime_for(Path("unknown.xyz")) == "audio/wav"


def test_merge_diarization():
    from mip.engines.speaker.diarization import DiarizationSegment

    transcript = TranscriptionResult(
        segments=[
            TranscriptSegment("Hello world", 0.0, 2.0, None, 0.9, "en"),
            TranscriptSegment("How are you", 3.0, 5.0, None, 0.8, "en"),
        ],
        language="en",
        full_text="Hello world How are you",
        duration=5.0,
        backend_used="test",
    )

    diarization = [
        DiarizationSegment(start=0.0, end=2.5, speaker_label="SPEAKER_00"),
        DiarizationSegment(start=2.8, end=5.5, speaker_label="SPEAKER_01"),
    ]

    result = merge_diarization_with_transcript(transcript, diarization)
    assert result.segments[0].speaker_label == "SPEAKER_00"
    assert result.segments[1].speaker_label == "SPEAKER_01"


def test_merge_diarization_no_overlap():
    transcript = TranscriptionResult(
        segments=[TranscriptSegment("test", 10.0, 12.0, None, 1.0, "en")],
        language="en",
        full_text="test",
        duration=12.0,
    )
    from mip.engines.speaker.diarization import DiarizationSegment
    diarization = [DiarizationSegment(start=0.0, end=5.0, speaker_label="SPEAKER_00")]
    result = merge_diarization_with_transcript(transcript, diarization)
    assert result.segments[0].speaker_label is None
