"""DB sync engine — bidirectional Supabase ↔ local SQLite sync.

Used when DB_MODE="both" (e.g., Android/PC that needs offline + cloud).
Strategy: last-write-wins based on updated_at timestamp.
"""
from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Type

import structlog
from sqlalchemy import inspect, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from mip.core.config import settings
from mip.core.database import AsyncSessionLocal, LocalAsyncSessionLocal

log = structlog.get_logger(__name__)

# Tables synced in order (respects FK dependencies)
SYNC_TABLES = [
    "organizations",
    "users",
    "speakers",
    "meetings",
    "speaker_meeting_map",
    "transcript_segments",
    "tasks",
    "emails",
    "meeting_insights",
    "meeting_memory",
    "domain_events",
]


async def sync_cloud_to_local(since: datetime | None = None) -> dict[str, int]:
    """Pull records updated after `since` from Supabase into local SQLite."""
    if not LocalAsyncSessionLocal:
        log.warning("sync.local_db_not_configured")
        return {}

    counts: dict[str, int] = {}
    async with AsyncSessionLocal() as cloud_db, LocalAsyncSessionLocal() as local_db:
        for table in SYNC_TABLES:
            count = await _sync_table_cloud_to_local(table, cloud_db, local_db, since)
            counts[table] = count
        await local_db.commit()

    log.info("sync.cloud_to_local_done", counts=counts)
    return counts


async def sync_local_to_cloud(since: datetime | None = None) -> dict[str, int]:
    """Push locally-created/updated records up to Supabase."""
    if not LocalAsyncSessionLocal:
        log.warning("sync.local_db_not_configured")
        return {}

    counts: dict[str, int] = {}
    async with LocalAsyncSessionLocal() as local_db, AsyncSessionLocal() as cloud_db:
        for table in SYNC_TABLES:
            count = await _sync_table_local_to_cloud(table, local_db, cloud_db, since)
            counts[table] = count
        await cloud_db.commit()

    log.info("sync.local_to_cloud_done", counts=counts)
    return counts


async def _sync_table_cloud_to_local(
    table: str,
    source: AsyncSession,
    dest: AsyncSession,
    since: datetime | None,
) -> int:
    query = f"SELECT * FROM {table}"
    if since:
        query += f" WHERE updated_at > :since"

    params = {"since": since} if since else {}
    result = await source.execute(text(query), params)
    rows = result.mappings().all()

    for row in rows:
        row_dict = dict(row)
        cols = ", ".join(row_dict.keys())
        placeholders = ", ".join(f":{k}" for k in row_dict.keys())
        update_set = ", ".join(f"{k} = excluded.{k}" for k in row_dict.keys() if k != "id")
        upsert_sql = (
            f"INSERT INTO {table} ({cols}) VALUES ({placeholders}) "
            f"ON CONFLICT (id) DO UPDATE SET {update_set}"
        )
        await dest.execute(text(upsert_sql), row_dict)

    return len(rows)


async def _sync_table_local_to_cloud(
    table: str,
    source: AsyncSession,
    dest: AsyncSession,
    since: datetime | None,
) -> int:
    return await _sync_table_cloud_to_local(table, source, dest, since)


class SyncScheduler:
    """Background task that periodically syncs when DB_MODE='both'."""

    def __init__(self, interval_seconds: int = 60) -> None:
        self._interval = interval_seconds
        self._last_sync: datetime | None = None
        self._running = False

    async def start(self) -> None:
        if settings.DB_MODE != "both":
            return
        self._running = True
        log.info("sync_scheduler.started", interval=self._interval)
        while self._running:
            try:
                await sync_cloud_to_local(since=self._last_sync)
                await sync_local_to_cloud(since=self._last_sync)
                self._last_sync = datetime.utcnow()
            except Exception as exc:
                log.error("sync_scheduler.error", error=str(exc))
            await asyncio.sleep(self._interval)

    def stop(self) -> None:
        self._running = False


sync_scheduler = SyncScheduler()
