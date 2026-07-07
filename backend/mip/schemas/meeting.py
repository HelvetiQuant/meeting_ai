"""Pydantic request/response schemas for meeting resources."""
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field, computed_field


class ParticipantRead(BaseModel):
    id: UUID
    meeting_id: UUID
    first_name: str
    last_name: str
    email: Optional[str] = None
    company: Optional[str] = None
    role: Optional[str] = None
    transcription_approved: bool = False
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ParticipantCreate(BaseModel):
    first_name: str
    last_name: str
    email: Optional[str] = None
    company: Optional[str] = None
    role: Optional[str] = None
    transcription_approved: bool = False


class ParticipantUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    company: Optional[str] = None
    role: Optional[str] = None
    transcription_approved: Optional[bool] = None


class MeetingCreate(BaseModel):
    title: Optional[str] = None
    type: str = "unknown"
    language: str = "en"
    company: Optional[str] = None
    department: Optional[str] = None
    person_in_charge: Optional[str] = None
    source: str = "unknown"  # desktop | phone | web | upload
    is_confidential: bool = False
    # 5-word passphrase (voice or text). Required when is_confidential=True.
    passphrase: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    participants: list[ParticipantCreate] = Field(default_factory=list)
    start_time: Optional[datetime] = None
    expected_participant_count: Optional[int] = None


class MeetingRead(BaseModel):
    id: UUID
    organization_id: UUID
    created_by: UUID
    title: Optional[str]
    type: str
    status: str
    company: Optional[str] = None
    department: Optional[str] = None
    person_in_charge: Optional[str] = None
    source: str = "unknown"
    is_confidential: bool = False
    start_time: Optional[datetime]
    end_time: Optional[datetime]
    duration_seconds: Optional[float]
    expected_participant_count: Optional[int] = None
    language: str
    participants: list[ParticipantRead] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def participant_count(self) -> int:
        return len(self.participants)

    model_config = {"from_attributes": True}


class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    company: Optional[str] = None
    department: Optional[str] = None
    person_in_charge: Optional[str] = None
    start_time: Optional[datetime] = None
    expected_participant_count: Optional[int] = None
    metadata: Optional[dict[str, Any]] = None


class TranscriptSegmentRead(BaseModel):
    id: UUID
    meeting_id: UUID
    speaker_id: Optional[UUID]
    text: str
    timestamp_start: float
    timestamp_end: float
    confidence: float
    language: str

    model_config = {"from_attributes": True}


class SpeakerRead(BaseModel):
    id: UUID
    name: Optional[str]
    organization_id: Optional[UUID]
    confidence_score: float
    first_seen: Optional[datetime]
    last_seen: Optional[datetime]
    metadata: dict[str, Any] = Field(default_factory=dict)

    model_config = {"from_attributes": True}


class SpeakerCreate(BaseModel):
    name: Optional[str] = None
    organization_id: Optional[UUID] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class TaskRead(BaseModel):
    id: UUID
    meeting_id: UUID
    description: str
    assignee_name: Optional[str]
    due_date: Optional[datetime]
    priority: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TaskCreate(BaseModel):
    description: str
    assignee_name: Optional[str] = None
    due_date: Optional[datetime] = None
    priority: str = "medium"


class EmailRead(BaseModel):
    id: UUID
    meeting_id: UUID
    email_type: str
    subject: str
    body_html: str
    body_text: str
    status: str
    to_addresses: list[str]
    cc_addresses: list[str] = Field(default_factory=list)
    created_at: datetime

    model_config = {"from_attributes": True}


class InsightRead(BaseModel):
    id: UUID
    meeting_id: UUID
    insight_type: str
    data: dict[str, Any]
    confidence: float
    created_at: datetime

    model_config = {"from_attributes": True}


class UnlockRequest(BaseModel):
    passphrase: str


class UnlockResponse(BaseModel):
    transcript: list[TranscriptSegmentRead]
    insights: list[InsightRead]
