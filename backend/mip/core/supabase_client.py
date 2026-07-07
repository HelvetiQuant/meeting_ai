"""Supabase Python client wrapper (for Storage + Realtime + Auth if needed)."""
from __future__ import annotations

from functools import lru_cache
from typing import Optional

import structlog

from mip.core.config import settings

log = structlog.get_logger(__name__)

_client = None


def get_supabase_client():
    """Return a Supabase client (service-role key for backend operations)."""
    global _client
    if _client is not None:
        return _client

    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        log.warning("supabase.not_configured")
        return None

    try:
        from supabase import create_client, Client
        _client = create_client(settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY)
        log.info("supabase.client_ready", url=settings.SUPABASE_URL)
        return _client
    except ImportError:
        log.warning("supabase.sdk_not_installed", hint="pip install supabase")
        return None


async def upload_audio_to_storage(bucket: str, path: str, data: bytes, content_type: str = "audio/wav") -> str:
    """Upload audio bytes to Supabase Storage and return public URL."""
    client = get_supabase_client()
    if not client:
        raise RuntimeError("Supabase client not available")

    response = client.storage.from_(bucket).upload(path, data, {"content-type": content_type})
    public_url = client.storage.from_(bucket).get_public_url(path)
    log.info("supabase.storage_uploaded", path=path)
    return public_url


async def get_signed_url(bucket: str, path: str, expires_in: int = 3600) -> str:
    client = get_supabase_client()
    if not client:
        raise RuntimeError("Supabase client not available")
    response = client.storage.from_(bucket).create_signed_url(path, expires_in)
    return response.get("signedURL", "")
