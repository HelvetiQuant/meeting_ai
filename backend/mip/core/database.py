"""Async SQLAlchemy engine + session factory.

Supports three modes controlled by DB_MODE env var:
  - "supabase"  → Supabase Postgres via asyncpg
  - "local"     → SQLite via aiosqlite (offline: Android/PC)
  - "both"      → Supabase primary, SQLite mirror (sync via SyncEngine)
"""
from __future__ import annotations

from urllib.parse import quote

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
    AsyncEngine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import StaticPool

from mip.core.config import settings


def _safe_url(url: str) -> str:
    """URL-encode the password portion of a database URL to handle special chars."""
    # Manual parse: scheme://user:password@host:port/path
    if "://" not in url:
        return url
    scheme, rest = url.split("://", 1)
    if "@" not in rest:
        return url
    creds, hostpart = rest.split("@", 1)
    if ":" not in creds:
        return url
    user, password = creds.split(":", 1)
    encoded_pw = quote(password, safe="")
    return f"{scheme}://{user}:{encoded_pw}@{hostpart}"


def _build_engine(url: str, is_sqlite: bool = False) -> AsyncEngine:
    safe_url = url if is_sqlite else _safe_url(url)
    if is_sqlite:
        return create_async_engine(
            url,
            echo=settings.APP_ENV == "development",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    return create_async_engine(
        safe_url,
        echo=settings.APP_ENV == "development",
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
    )


# ── Primary engine (Supabase or SQLite) ──────────────────────────────────────
_is_sqlite = settings.DB_MODE == "local"
engine = _build_engine(settings.active_database_url, is_sqlite=_is_sqlite)

# ── Local mirror engine (only used when DB_MODE == "both") ───────────────────
local_engine: AsyncEngine | None = None
if settings.DB_MODE == "both":
    local_engine = _build_engine(settings.LOCAL_DB_URL, is_sqlite=True)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

LocalAsyncSessionLocal: async_sessionmaker | None = None
if local_engine:
    LocalAsyncSessionLocal = async_sessionmaker(
        bind=local_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:  # type: ignore[override]
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_local_db() -> AsyncSession:  # type: ignore[override]
    """Yield a local SQLite session (offline mode / Android)."""
    factory = LocalAsyncSessionLocal or AsyncSessionLocal
    async with factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
