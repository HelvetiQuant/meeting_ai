"""FastAPI application factory."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator

from mip.core.config import settings
from mip.core.logging import configure_logging
from mip.core.event_bus import event_bus
from mip.core.sync import sync_scheduler

log = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    log.info("mip.startup", env=settings.APP_ENV, db_mode=settings.DB_MODE)

    # Connect event bus
    await event_bus.connect()

    # Register event handlers
    _register_event_handlers()

    # Start background event consumer
    consumer_task = asyncio.create_task(event_bus.consume("api-consumer"))

    # Start DB sync scheduler if needed
    sync_task = None
    if settings.DB_MODE == "both":
        sync_task = asyncio.create_task(sync_scheduler.start())

    # Close Neo4j on shutdown
    yield

    consumer_task.cancel()
    if sync_task:
        sync_task.cancel()
        sync_scheduler.stop()

    await event_bus.disconnect()

    from mip.engines.knowledge.graph import close_driver
    await close_driver()

    log.info("mip.shutdown")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Meeting Intelligence Platform",
        version="1.0.0",
        description="Enterprise AI-powered meeting intelligence system",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # ── CORS ─────────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.APP_ENV == "development" else [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Prometheus ────────────────────────────────────────────────────────────
    if settings.PROMETHEUS_ENABLED:
        Instrumentator().instrument(app).expose(app)

    # ── Routers ───────────────────────────────────────────────────────────────
    from mip.api.auth import router as auth_router
    from mip.api.meetings import router as meetings_router
    from mip.api.participants import router as participants_router
    from mip.api.speakers import router as speakers_router
    from mip.api.ai_gateway import router as ai_router
    from mip.api.knowledge import router as knowledge_router
    from mip.api.tasks import router as tasks_router
    from mip.api.insights import router as insights_router
    from mip.api.memory import router as memory_router
    from mip.ws.routes import router as ws_router
    from mip.api.integrations import router as integrations_router

    app.include_router(auth_router)
    app.include_router(meetings_router)
    app.include_router(participants_router)
    app.include_router(speakers_router)
    app.include_router(ai_router)
    app.include_router(knowledge_router)
    app.include_router(tasks_router)
    app.include_router(insights_router)
    app.include_router(memory_router)
    app.include_router(ws_router)
    app.include_router(integrations_router)

    # ── Health check ──────────────────────────────────────────────────────────
    @app.get("/health", tags=["ops"])
    async def health():
        ai_ok = bool(settings.OPENAI_API_KEY) or settings.LOCAL_LLM_ENABLED
        whisper_ok = settings.TRANSCRIPTION_BACKEND in {"openai_api", "local_whisper"}
        return {
            "status": "ok",
            "env": settings.APP_ENV,
            "db_mode": settings.DB_MODE,
            "ai": "ok" if ai_ok else "not_configured",
            "whisper": "ok" if whisper_ok else "not_configured",
        }

    # ── Global exception handler ──────────────────────────────────────────────
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        log.error("unhandled_exception", path=request.url.path, error=str(exc))
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    return app


def _register_event_handlers() -> None:
    from mip.core.events import EventType

    async def on_transcript_completed(event):
        log.info("event_handler.transcript_completed", aggregate_id=str(event.aggregate_id))

    async def on_workflow_triggered(event):
        log.info("event_handler.workflow_triggered", payload=event.payload)

    event_bus.subscribe(EventType.TRANSCRIPT_COMPLETED, on_transcript_completed)
    event_bus.subscribe(EventType.WORKFLOW_TRIGGERED, on_workflow_triggered)


app = create_app()
