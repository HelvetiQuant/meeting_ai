"""Multi-tenant access control helpers."""
from __future__ import annotations

import uuid

from fastapi import HTTPException

from mip.core.config import settings
from mip.models.meeting import Meeting


def org_id_from_claims(claims: dict) -> uuid.UUID:
    raw = claims.get("org_id") or settings.ORG_DEFAULT_ID
    return uuid.UUID(raw)


def user_id_from_claims(claims: dict) -> uuid.UUID:
    return uuid.UUID(claims["sub"])


def assert_meeting_access(meeting: Meeting, claims: dict) -> None:
    """Raise 404 if the meeting does not belong to the caller's organization."""
    if meeting.organization_id != org_id_from_claims(claims):
        raise HTTPException(status_code=404, detail="Meeting not found")
