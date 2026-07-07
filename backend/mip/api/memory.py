"""Long-term memory API — list, search (recall), and manually add memories."""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from mip.core.database import get_db
from mip.core.security import get_current_user
from mip.core.config import settings
from mip.core.redaction import redact_participant_details
from mip.models.meeting import Meeting, MeetingMemory
from mip.ai.memory import store_memory, recall_memories
from sqlalchemy.orm import selectinload

router = APIRouter(prefix="/memory", tags=["memory"])


class MemoryOut(BaseModel):
    id: uuid.UUID
    meeting_id: Optional[uuid.UUID]
    company: Optional[str]
    department: Optional[str]
    person_in_charge: Optional[str]
    memory_type: str
    content: str
    importance: float

    model_config = {"from_attributes": True}


class MemoryCreate(BaseModel):
    content: str
    memory_type: str = "fact"
    company: Optional[str] = None
    department: Optional[str] = None
    person_in_charge: Optional[str] = None
    importance: float = 0.5


def _org_id(claims: dict) -> uuid.UUID:
    return uuid.UUID(claims.get("org_id") or settings.ORG_DEFAULT_ID)


async def _redact_memory(memory: MeetingMemory, db: AsyncSession) -> None:
    """Redact participant details inside a memory tied to a meeting."""
    if not memory.meeting_id:
        return
    result = await db.execute(
        select(Meeting)
        .options(selectinload(Meeting.participants))
        .where(Meeting.id == memory.meeting_id)
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        return
    unapproved = [p for p in meeting.participants if not p.transcription_approved]
    if not unapproved:
        return
    db.expunge(memory)
    memory.content = redact_participant_details(memory.content, unapproved)
    memory.person_in_charge = redact_participant_details(memory.person_in_charge or "", unapproved) or None
    memory.company = redact_participant_details(memory.company or "", unapproved) or None
    memory.department = redact_participant_details(memory.department or "", unapproved) or None


@router.get("", response_model=list[MemoryOut])
async def list_memory(
    company: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    person_in_charge: Optional[str] = Query(None),
    memory_type: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 50,
    claims: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    q = select(MeetingMemory).where(MeetingMemory.organization_id == _org_id(claims))
    if company:
        q = q.where(MeetingMemory.company == company)
    if department:
        q = q.where(MeetingMemory.department == department)
    if person_in_charge:
        q = q.where(MeetingMemory.person_in_charge == person_in_charge)
    if memory_type:
        q = q.where(MeetingMemory.memory_type == memory_type)
    q = q.order_by(MeetingMemory.importance.desc(), MeetingMemory.created_at.desc())
    q = q.offset(skip).limit(limit)
    result = await db.execute(q)
    memories = result.scalars().all()
    for memory in memories:
        await _redact_memory(memory, db)
    return memories


@router.get("/recall", response_model=list[MemoryOut])
async def recall(
    query: str = Query(..., min_length=2),
    company: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    person_in_charge: Optional[str] = Query(None),
    limit: int = 5,
    claims: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    memories = await recall_memories(
        db,
        organization_id=_org_id(claims),
        query=query,
        company=company,
        department=department,
        person_in_charge=person_in_charge,
        limit=limit,
    )
    for memory in memories:
        await _redact_memory(memory, db)
    return memories


@router.post("", response_model=MemoryOut, status_code=201)
async def add_memory(
    body: MemoryCreate,
    claims: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    memory = await store_memory(
        db,
        organization_id=_org_id(claims),
        content=body.content,
        memory_type=body.memory_type,
        company=body.company,
        department=body.department,
        person_in_charge=body.person_in_charge,
        importance=body.importance,
    )
    return memory
