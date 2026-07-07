"""Redis Streams-based event bus."""
import json
import asyncio
import structlog
from typing import Callable, Awaitable
from uuid import UUID

import redis.asyncio as aioredis

from mip.core.config import settings
from mip.core.events import DomainEvent

log = structlog.get_logger(__name__)

STREAM_NAME = "mip:events"
CONSUMER_GROUP = "mip-workers"


class EventBus:
    def __init__(self) -> None:
        self._redis: aioredis.Redis | None = None
        self._handlers: dict[str, list[Callable[[DomainEvent], Awaitable[None]]]] = {}

    async def connect(self) -> None:
        try:
            self._redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
            await self._redis.ping()
            try:
                await self._redis.xgroup_create(STREAM_NAME, CONSUMER_GROUP, id="0", mkstream=True)
            except aioredis.ResponseError as exc:
                if "BUSYGROUP" not in str(exc):
                    raise
            log.info("event_bus.connected", stream=STREAM_NAME)
        except Exception as exc:
            log.warning("event_bus.connect_failed", error=str(exc), hint="Redis not available — events disabled")
            self._redis = None

    async def disconnect(self) -> None:
        if self._redis:
            await self._redis.aclose()

    async def publish(self, event: DomainEvent) -> None:
        if not self._redis:
            log.debug("event_bus.publish_skipped", reason="redis not connected")
            return
        payload = event.model_dump_json()
        msg_id = await self._redis.xadd(STREAM_NAME, {"data": payload})
        log.debug("event_bus.published", event_type=event.event_type, msg_id=msg_id)

    def subscribe(self, event_type: str, handler: Callable[[DomainEvent], Awaitable[None]]) -> None:
        self._handlers.setdefault(event_type, []).append(handler)

    async def consume(self, consumer_name: str = "worker-1", block_ms: int = 1000) -> None:
        if not self._redis:
            log.info("event_bus.consume_skipped", reason="redis not connected")
            return
        log.info("event_bus.consuming", consumer=consumer_name)
        while True:
            try:
                results = await self._redis.xreadgroup(
                    CONSUMER_GROUP,
                    consumer_name,
                    {STREAM_NAME: ">"},
                    count=10,
                    block=block_ms,
                )
                if not results:
                    continue
                for _stream, messages in results:
                    for msg_id, data in messages:
                        await self._dispatch(msg_id, data)
            except asyncio.CancelledError:
                break
            except Exception as exc:
                log.error("event_bus.consume_error", error=str(exc))
                await asyncio.sleep(1)

    async def _dispatch(self, msg_id: str, data: dict) -> None:
        assert self._redis
        try:
            event = DomainEvent.model_validate_json(data["data"])
            handlers = self._handlers.get(event.event_type, [])
            for handler in handlers:
                await handler(event)
            await self._redis.xack(STREAM_NAME, CONSUMER_GROUP, msg_id)
        except Exception as exc:
            log.error("event_bus.dispatch_error", msg_id=msg_id, error=str(exc))
            await self._move_to_dlq(msg_id, data, str(exc))

    async def _move_to_dlq(self, msg_id: str, data: dict, error: str) -> None:
        assert self._redis
        await self._redis.xadd(
            f"{STREAM_NAME}:dlq",
            {"original_id": msg_id, "data": data.get("data", ""), "error": error},
        )
        await self._redis.xack(STREAM_NAME, CONSUMER_GROUP, msg_id)


event_bus = EventBus()
