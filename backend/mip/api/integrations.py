"""Integration management endpoints (Gmail, Microsoft, Slack)."""
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from mip.core.database import get_db
from mip.core.security import get_current_user, require_role
from mip.core.config import settings
from mip.models.user import User
from mip.integrations import gmail, slack

router = APIRouter(prefix="/integrations", tags=["integrations"])


async def _current_user(db: AsyncSession, claims: dict) -> User:
    user_id = uuid.UUID(claims["sub"])
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.get("/google/auth")
async def google_auth_start(claims: dict = Depends(get_current_user)):
    url = gmail.get_gmail_auth_url()
    return {"auth_url": url}


@router.get("/google/callback")
async def google_callback(
    code: str = Query(...),
    claims: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    credentials_json = await gmail.exchange_gmail_code(code)
    user = await _current_user(db, claims)
    meta = dict(user.metadata_ or {})
    meta["gmail_credentials"] = credentials_json
    meta["gmail_connected_at"] = datetime.now(timezone.utc).isoformat()
    user.metadata_ = meta
    await db.flush()
    return {"status": "connected", "provider": "gmail"}


@router.get("/google/status")
async def google_status(
    claims: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    user = await _current_user(db, claims)
    connected = bool((user.metadata_ or {}).get("gmail_credentials"))
    return {"connected": connected, "provider": "gmail"}


@router.post("/slack/test")
async def test_slack(channel: str, claims: dict = Depends(require_role("admin"))):
    ok = await slack.post_message(channel, "MIP connected successfully!")
    return {"sent": ok}
