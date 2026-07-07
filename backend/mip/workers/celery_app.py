"""Celery application factory."""
from celery import Celery
from mip.core.config import settings

celery_app = Celery(
    "mip",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["mip.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "mip.workers.tasks.process_meeting": {"queue": "ai"},
        "mip.workers.tasks.send_email": {"queue": "email"},
        "mip.workers.tasks.sync_crm": {"queue": "integrations"},
    },
)
