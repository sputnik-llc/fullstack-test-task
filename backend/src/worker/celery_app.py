from celery import Celery

from src.core.config import settings

celery_app = Celery(
    "file_tasks",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["src.worker.tasks"],
)

celery_app.conf.update(
    broker_connection_timeout=settings.broker_timeout_seconds,
    broker_transport_options={
        "socket_connect_timeout": settings.broker_timeout_seconds,
        "socket_timeout": settings.broker_timeout_seconds,
    },
    broker_connection_retry_on_startup=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
)
