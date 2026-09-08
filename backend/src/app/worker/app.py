from celery import Celery

from app.config import REDIS_URL

celery_app = Celery(
    "file_tasks",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["app.worker.tasks"],
)
