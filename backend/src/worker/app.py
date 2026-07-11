"""Celery application instance."""

from celery import Celery

from src.settings import get_settings

settings = get_settings()

celery_app = Celery(
    "file_exchange",
    broker=settings.broker_url,
    backend=settings.broker_url,
    include=["src.worker.jobs"],
)
celery_app.conf.update(
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    broker_connection_retry_on_startup=True,
)
