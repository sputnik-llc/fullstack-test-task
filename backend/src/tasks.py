import asyncio

from celery import Celery, chain

from src.config import REDIS_URL
from src.file_processing import (
    extract_file_metadata as extract_file_metadata_service,
)
from src.file_processing import (
    scan_file_for_threats as scan_file_for_threats_service,
)
from src.file_processing import (
    send_file_alert as send_file_alert_service,
)

_worker_loop: asyncio.AbstractEventLoop | None = None

celery_app = Celery("file_tasks", broker=REDIS_URL, backend=REDIS_URL)


def enqueue_file_processing(file_id: str) -> None:
    chain(
        scan_file_for_threats.si(file_id),
        extract_file_metadata.si(file_id),
        send_file_alert.si(file_id),
    ).apply_async()


def run_in_worker_loop(coroutine):
    global _worker_loop

    if _worker_loop is None or _worker_loop.is_closed():
        _worker_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_worker_loop)

    return _worker_loop.run_until_complete(coroutine)


@celery_app.task
def scan_file_for_threats(file_id: str) -> None:
    run_in_worker_loop(scan_file_for_threats_service(file_id))


@celery_app.task
def extract_file_metadata(file_id: str) -> None:
    run_in_worker_loop(extract_file_metadata_service(file_id))


@celery_app.task
def send_file_alert(file_id: str) -> None:
    run_in_worker_loop(send_file_alert_service(file_id))
