"""Celery application.

``include`` lists the module that registers tasks, so the worker picks them up
automatically. ``broker_connection_retry_on_startup`` makes the worker tolerate
Redis not being ready yet at boot (the original compose had no such ordering
guarantee).
"""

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
    # One task at a time per worker process: our tasks are short and do file IO,
    # so we'd rather spread work across processes than prefetch a backlog.
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
)
