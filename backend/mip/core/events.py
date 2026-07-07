"""Domain events definitions — single source of truth for the event bus."""
from enum import StrEnum
from datetime import datetime
from typing import Any, Optional
from uuid import UUID, uuid4
from pydantic import BaseModel, Field


class EventType(StrEnum):
    MEETING_CREATED = "meeting.created"
    MEETING_STARTED = "meeting.started"
    MEETING_ENDED = "meeting.ended"
    AUDIO_CHUNK_RECEIVED = "audio.chunk_received"
    VOICE_SEGMENT_DETECTED = "audio.voice_segment_detected"
    SPEAKER_DIARIZED = "speaker.diarized"
    SPEAKER_IDENTIFIED = "speaker.identified"
    TRANSCRIPT_CHUNK_CREATED = "transcript.chunk_created"
    TRANSCRIPT_COMPLETED = "transcript.completed"
    MEETING_CLASSIFIED = "meeting.classified"
    ENTITIES_EXTRACTED = "ai.entities_extracted"
    INSIGHTS_GENERATED = "ai.insights_generated"
    TASKS_GENERATED = "ai.tasks_generated"
    EMAIL_DRAFT_CREATED = "email.draft_created"
    WORKFLOW_TRIGGERED = "workflow.triggered"
    CRM_UPDATED = "crm.updated"
    NOTIFICATION_SENT = "notification.sent"
    KNOWLEDGE_INDEXED = "knowledge.indexed"
    MEETING_ARCHIVED = "meeting.archived"


class DomainEvent(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    event_type: EventType
    aggregate_id: UUID
    aggregate_type: str
    payload: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    version: int = 1

    class Config:
        use_enum_values = True


# ---------- Typed event factories ----------

def meeting_created_event(meeting_id: UUID, org_id: UUID, meeting_type: str) -> DomainEvent:
    return DomainEvent(
        event_type=EventType.MEETING_CREATED,
        aggregate_id=meeting_id,
        aggregate_type="meeting",
        payload={"org_id": str(org_id), "meeting_type": meeting_type},
    )


def audio_chunk_received_event(meeting_id: UUID, chunk_index: int, s3_key: str, duration_ms: int) -> DomainEvent:
    return DomainEvent(
        event_type=EventType.AUDIO_CHUNK_RECEIVED,
        aggregate_id=meeting_id,
        aggregate_type="meeting",
        payload={"chunk_index": chunk_index, "s3_key": s3_key, "duration_ms": duration_ms},
    )


def speaker_identified_event(meeting_id: UUID, speaker_id: UUID, confidence: float, segment_start: float, segment_end: float) -> DomainEvent:
    return DomainEvent(
        event_type=EventType.SPEAKER_IDENTIFIED,
        aggregate_id=meeting_id,
        aggregate_type="meeting",
        payload={
            "speaker_id": str(speaker_id),
            "confidence": confidence,
            "segment_start": segment_start,
            "segment_end": segment_end,
        },
    )


def transcript_completed_event(meeting_id: UUID, transcript_id: UUID) -> DomainEvent:
    return DomainEvent(
        event_type=EventType.TRANSCRIPT_COMPLETED,
        aggregate_id=meeting_id,
        aggregate_type="meeting",
        payload={"transcript_id": str(transcript_id)},
    )


def workflow_triggered_event(meeting_id: UUID, workflow_type: str) -> DomainEvent:
    return DomainEvent(
        event_type=EventType.WORKFLOW_TRIGGERED,
        aggregate_id=meeting_id,
        aggregate_type="meeting",
        payload={"workflow_type": workflow_type},
    )
