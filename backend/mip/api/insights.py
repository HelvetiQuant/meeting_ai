"""Insights API — org-scoped aggregated insights across all meetings."""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from mip.core.database import get_db
from mip.core.security import get_current_user
from mip.core.config import settings
from mip.models.meeting import MeetingInsight, Meeting

router = APIRouter(prefix="/insights", tags=["insights"])


class InsightOut(BaseModel):
    id: uuid.UUID
    meeting_id: uuid.UUID
    meeting_title: Optional[str]
    insight_type: str
    data: dict
    confidence: float
    created_at: str

    class Config:
        from_attributes = True


@router.get("", response_model=list[InsightOut])
async def list_insights(
    insight_type: Optional[str] = Query(None),
    skip: int = 0,
    limit: int = 50,
    claims: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    org_id = uuid.UUID(claims.get("org_id") or settings.ORG_DEFAULT_ID)

    # Join with meetings to filter by org and optionally return meeting title
    q = (
        select(MeetingInsight, Meeting.title)
        .join(Meeting, Meeting.id == MeetingInsight.meeting_id)
        .where(Meeting.organization_id == org_id)
    )
    if insight_type:
        q = q.where(MeetingInsight.insight_type == insight_type)

    q = q.offset(skip).limit(limit).order_by(MeetingInsight.created_at.desc())
    rows = (await db.execute(q)).all()

    return [
        InsightOut(
            id=ins.id,
            meeting_id=ins.meeting_id,
            meeting_title=title,
            insight_type=ins.insight_type,
            data=ins.data or {},
            confidence=ins.confidence or 1.0,
            created_at=ins.created_at.isoformat() if ins.created_at else "",
        )
        for ins, title in rows
    ]
