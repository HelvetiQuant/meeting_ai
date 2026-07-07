"""Participant CRUD + transcription approval endpoints."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from mip.core.database import get_db
from mip.core.security import get_current_user, require_role
from mip.core.access import assert_meeting_access
from mip.models.meeting import Meeting, Participant
from mip.schemas.meeting import ParticipantCreate, ParticipantRead, ParticipantUpdate

router = APIRouter(prefix="/meetings", tags=["participants"])


async def _get_meeting_or_404(meeting_id: uuid.UUID, db: AsyncSession, claims: dict) -> Meeting:
    result = await db.execute(
        select(Meeting)
        .options(selectinload(Meeting.participants))
        .where(Meeting.id == meeting_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    assert_meeting_access(meeting, claims)
    return meeting


async def _get_participant_or_404(
    meeting_id: uuid.UUID, participant_id: uuid.UUID, db: AsyncSession, claims: dict
) -> Participant:
    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    participant = next((p for p in meeting.participants if p.id == participant_id), None)
    if not participant:
        raise HTTPException(status_code=404, detail="Participant not found")
    return participant


@router.get("/{meeting_id}/participants", response_model=list[ParticipantRead])
async def list_participants(
    meeting_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    return meeting.participants


@router.post("/{meeting_id}/participants", response_model=ParticipantRead, status_code=status.HTTP_201_CREATED)
async def create_participant(
    meeting_id: uuid.UUID,
    body: ParticipantCreate,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(require_role("member")),
):
    meeting = await _get_meeting_or_404(meeting_id, db, claims)
    participant = Participant(
        meeting_id=meeting.id,
        first_name=body.first_name,
        last_name=body.last_name,
        email=body.email,
        company=body.company,
        role=body.role,
        transcription_approved=body.transcription_approved,
    )
    db.add(participant)
    await db.flush()
    await db.refresh(participant)
    return participant


@router.patch("/{meeting_id}/participants/{participant_id}", response_model=ParticipantRead)
async def update_participant(
    meeting_id: uuid.UUID,
    participant_id: uuid.UUID,
    body: ParticipantUpdate,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(require_role("member")),
):
    participant = await _get_participant_or_404(meeting_id, participant_id, db, claims)
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(participant, field, value)
    await db.flush()
    await db.refresh(participant)
    return participant


@router.delete("/{meeting_id}/participants/{participant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_participant(
    meeting_id: uuid.UUID,
    participant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(require_role("member")),
):
    participant = await _get_participant_or_404(meeting_id, participant_id, db, claims)
    await db.delete(participant)
    await db.flush()
    return None


@router.post("/{meeting_id}/participants/{participant_id}/approve-transcription", response_model=ParticipantRead)
async def approve_transcription(
    meeting_id: uuid.UUID,
    participant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    participant = await _get_participant_or_404(meeting_id, participant_id, db, claims)
    participant.transcription_approved = True
    await db.flush()
    await db.refresh(participant)
    return participant


@router.post("/{meeting_id}/participants/{participant_id}/revoke-transcription", response_model=ParticipantRead)
async def revoke_transcription(
    meeting_id: uuid.UUID,
    participant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(require_role("member")),
):
    participant = await _get_participant_or_404(meeting_id, participant_id, db, claims)
    participant.transcription_approved = False
    await db.flush()
    await db.refresh(participant)
    return participant
