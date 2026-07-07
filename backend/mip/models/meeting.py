"""Meeting, Transcript, Speaker, Task, Email, Event ORM models."""
import uuid
from typing import Optional
from datetime import datetime

from sqlalchemy import String, Float, ForeignKey, Text, Integer, DateTime, Index, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector

from mip.core.database import Base
from mip.models.base import UUIDMixin, TimestampMixin
from mip.core.config import settings


class Speaker(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "speakers"

    name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    voice_embedding: Mapped[Optional[list[float]]] = mapped_column(
        Vector(settings.SPEAKER_EMBEDDING_DIM), nullable=True
    )
    organization_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), nullable=True, index=True
    )
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    first_seen: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_seen: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)

    transcript_segments: Mapped[list["TranscriptSegment"]] = relationship(
        "TranscriptSegment", back_populates="speaker"
    )
    meeting_maps: Mapped[list["SpeakerMeetingMap"]] = relationship(
        "SpeakerMeetingMap", back_populates="speaker"
    )


class Participant(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "participants"

    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    first_name: Mapped[str] = mapped_column(String(255), nullable=False)
    last_name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    company: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    role: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    transcription_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    meeting: Mapped["Meeting"] = relationship("Meeting", back_populates="participants")


class Meeting(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "meetings"

    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    type: Mapped[str] = mapped_column(String(50), default="unknown")
    status: Mapped[str] = mapped_column(String(50), default="created")
    # ── Archival / onboarding taxonomy ──
    company: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    department: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    person_in_charge: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    # Source of capture: "desktop" | "phone" | "web" | "upload"
    source: Mapped[str] = mapped_column(String(20), default="unknown", index=True)
    # ── Confidential meeting (envelope encryption) ──
    is_confidential: Mapped[bool] = mapped_column(default=False, index=True)
    passphrase_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    enc_salt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    wrapped_dek_user: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    wrapped_dek_master: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    start_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    audio_file_path: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    duration_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    expected_participant_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="en")
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict)

    transcript_segments: Mapped[list["TranscriptSegment"]] = relationship(
        "TranscriptSegment", back_populates="meeting", cascade="all, delete-orphan"
    )
    speaker_maps: Mapped[list["SpeakerMeetingMap"]] = relationship(
        "SpeakerMeetingMap", back_populates="meeting", cascade="all, delete-orphan"
    )
    tasks: Mapped[list["Task"]] = relationship(
        "Task", back_populates="meeting", cascade="all, delete-orphan"
    )
    emails: Mapped[list["Email"]] = relationship(
        "Email", back_populates="meeting", cascade="all, delete-orphan"
    )
    insights: Mapped[list["MeetingInsight"]] = relationship(
        "MeetingInsight", back_populates="meeting", cascade="all, delete-orphan"
    )
    participants: Mapped[list["Participant"]] = relationship(
        "Participant", back_populates="meeting", cascade="all, delete-orphan"
    )


class SpeakerMeetingMap(Base, UUIDMixin):
    __tablename__ = "speaker_meeting_map"

    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    speaker_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("speakers.id", ondelete="CASCADE"), nullable=False
    )
    role_detected: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    alias_in_meeting: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    meeting: Mapped["Meeting"] = relationship("Meeting", back_populates="speaker_maps")
    speaker: Mapped["Speaker"] = relationship("Speaker", back_populates="meeting_maps")


class TranscriptSegment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "transcript_segments"

    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    speaker_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("speakers.id"), nullable=True
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp_start: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp_end: Mapped[float] = mapped_column(Float, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    language: Mapped[str] = mapped_column(String(10), default="en")
    embedding: Mapped[Optional[list[float]]] = mapped_column(Vector(1536), nullable=True)

    meeting: Mapped["Meeting"] = relationship("Meeting", back_populates="transcript_segments")
    speaker: Mapped[Optional["Speaker"]] = relationship("Speaker", back_populates="transcript_segments")

    __table_args__ = (
        Index("ix_transcript_segments_meeting_start", "meeting_id", "timestamp_start"),
    )


class Task(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "tasks"

    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    assignee_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    assignee_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    priority: Mapped[str] = mapped_column(String(20), default="medium")
    status: Mapped[str] = mapped_column(String(50), default="pending")
    source_segment_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict)

    meeting: Mapped["Meeting"] = relationship("Meeting", back_populates="tasks")


class Email(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "emails"

    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    email_type: Mapped[str] = mapped_column(String(50), nullable=False)
    subject: Mapped[str] = mapped_column(String(512), nullable=False)
    body_html: Mapped[str] = mapped_column(Text, nullable=False)
    body_text: Mapped[str] = mapped_column(Text, nullable=False)
    to_addresses: Mapped[list] = mapped_column(JSON, default=list)
    cc_addresses: Mapped[list] = mapped_column(JSON, default=list)
    status: Mapped[str] = mapped_column(String(50), default="draft")
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    external_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    meeting: Mapped["Meeting"] = relationship("Meeting", back_populates="emails")


class MeetingInsight(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "meeting_insights"

    meeting_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    insight_type: Mapped[str] = mapped_column(String(50), nullable=False)
    data: Mapped[dict] = mapped_column(JSON, default=dict)
    model_used: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)

    meeting: Mapped["Meeting"] = relationship("Meeting", back_populates="insights")


class MeetingMemory(Base, UUIDMixin, TimestampMixin):
    """Long-term semantic memory — recalls context across meetings.

    Scoped by organization + company + department + person_in_charge so that
    recall can be narrowed to the most relevant prior context.
    """

    __tablename__ = "meeting_memory"

    organization_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    meeting_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meetings.id", ondelete="CASCADE"), nullable=True, index=True
    )
    company: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    department: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    person_in_charge: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    # "summary" | "decision" | "fact" | "preference" | "commitment"
    memory_type: Mapped[str] = mapped_column(String(50), default="summary", index=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[Optional[list[float]]] = mapped_column(Vector(1536), nullable=True)
    importance: Mapped[float] = mapped_column(Float, default=0.5)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict)


class DomainEventLog(Base, UUIDMixin):
    __tablename__ = "domain_events"

    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    aggregate_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    aggregate_type: Mapped[str] = mapped_column(String(100), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(Integer, default=1)
