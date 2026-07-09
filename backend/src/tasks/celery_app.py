from __future__ import annotations

from celery import Celery

from src.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "file_tasks",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["src.tasks.tasks"],
)
celery_app.conf.update(
    task_default_queue="files",
    task_track_started=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
)
