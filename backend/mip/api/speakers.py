"""Speaker management endpoints."""
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from mip.core.database import get_db
from mip.core.security import get_current_user, require_role
from mip.models.meeting import Speaker
from mip.schemas.meeting import SpeakerRead, SpeakerCreate

router = APIRouter(prefix="/speakers", tags=["speakers"])


@router.get("", response_model=list[SpeakerRead])
async def list_speakers(
    skip: int = 0,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    org_id = uuid.UUID(claims["org_id"]) if claims.get("org_id") else None
    q = select(Speaker).offset(skip).limit(limit).order_by(Speaker.last_seen.desc().nullslast())
    if org_id:
        q = q.where(Speaker.organization_id == org_id)
    result = await db.execute(q)
    return result.scalars().all()


@router.get("/{speaker_id}", response_model=SpeakerRead)
async def get_speaker(
    speaker_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
):
    result = await db.execute(select(Speaker).where(Speaker.id == speaker_id))
    speaker = result.scalar_one_or_none()
    if not speaker:
        raise HTTPException(status_code=404, detail="Speaker not found")
    return speaker


@router.patch("/{speaker_id}", response_model=SpeakerRead)
async def update_speaker_name(
    speaker_id: uuid.UUID,
    name: str,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(require_role("member")),
):
    result = await db.execute(select(Speaker).where(Speaker.id == speaker_id))
    speaker = result.scalar_one_or_none()
    if not speaker:
        raise HTTPException(status_code=404, detail="Speaker not found")
    speaker.name = name
    await db.flush()
    return speaker


@router.delete("/{speaker_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_speaker(
    speaker_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(require_role("admin")),
):
    result = await db.execute(select(Speaker).where(Speaker.id == speaker_id))
    speaker = result.scalar_one_or_none()
    if not speaker:
        raise HTTPException(status_code=404, detail="Speaker not found")
    await db.delete(speaker)
