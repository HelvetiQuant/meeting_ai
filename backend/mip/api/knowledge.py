"""Knowledge Graph query endpoints."""
import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from mip.core.database import get_db
from mip.core.redaction import redact_in_data
from mip.core.security import get_current_user, require_role
from mip.core.access import assert_meeting_access
from mip.models.meeting import Meeting
from mip.engines.knowledge.graph import query_meeting_graph, get_driver

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


@router.get("/meetings/{meeting_id}/graph")
async def get_meeting_graph(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    claims: dict = Depends(get_current_user),
) -> list[dict[str, Any]]:
    records = await query_meeting_graph(meeting_id)
    result = await db.execute(
        select(Meeting)
        .options(selectinload(Meeting.participants))
        .where(Meeting.id == uuid.UUID(meeting_id))
    )
    meeting = result.scalar_one_or_none()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found")
    assert_meeting_access(meeting, claims)
    unapproved = [p for p in meeting.participants if not p.transcription_approved]
    if unapproved:
        records = redact_in_data(records, unapproved)
    return records


@router.get("/health")
async def neo4j_health(claims: dict = Depends(require_role("admin"))) -> dict:
    driver = await get_driver()
    async with driver.session() as session:
        result = await session.run("RETURN 1 AS ok")
        record = await result.single()
        return {"neo4j": "ok" if record and record["ok"] == 1 else "error"}
