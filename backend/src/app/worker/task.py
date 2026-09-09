import logging
from asyncio import Runner
from contextlib import AsyncExitStack
from typing import ClassVar

from aiobotocore.session import AioSession
from celery import Task

from app.config import (
    DB_URL,
    S3_ACCESS_KEY_ID,
    S3_BUCKET,
    S3_CLIENT_CONFIG,
    S3_ENDPOINT_URL,
    S3_SECRET_ACCESS_KEY,
)
from app.db.database import Database
from app.repositories.alerts import AlertRepository
from app.repositories.files import FileRepository
from app.services.analyzer import FileAnalyzer
from app.services.processor import FileProcessor
from app.storage.s3 import S3FileStorage
from app.worker.request import FileProcessingRequest
from app.worker.worker import Worker

logger = logging.getLogger(__name__)


class WorkerTask(Task):
    abstract = True
    Request = FileProcessingRequest
    _worker: ClassVar[Worker | None] = None

    def on_retry(
        self,
        exc: Exception,
        task_id: str,
        args: tuple[object, ...],
        kwargs: dict[str, object],
        einfo: object,
    ) -> None:
        logger.warning(
            "Task failed; retry scheduled",
            exc_info=(type(exc), exc, exc.__traceback__),
            extra={"event_data": {"task_id": task_id, "task_name": self.name}},
        )

    @property
    def worker(self) -> Worker:
        worker = WorkerTask._worker
        if worker is None:
            raise RuntimeError(
                "Worker is not initialized: initialize_worker must run at process startup"
            )
        return worker


def initialize_worker(**kwargs: object) -> None:
    if WorkerTask._worker is not None:
        return

    runner = Runner()
    resources = AsyncExitStack()
    try:
        database = Database(DB_URL)
        resources.push_async_callback(database.close)
        session = AioSession()
        # Да, ради S3 тут целый огород с Runner и контекстами. Пока живём так:
        # Celery синхронный, клиент асинхронный, а переезжать на другой подход сейчас не будем.
        client = runner.run(
            resources.enter_async_context(
                session.create_client(
                    "s3",
                    endpoint_url=S3_ENDPOINT_URL,
                    aws_access_key_id=S3_ACCESS_KEY_ID,
                    aws_secret_access_key=S3_SECRET_ACCESS_KEY,
                    config=S3_CLIENT_CONFIG,
                )
            )
        )
        files = FileRepository(database.session_factory)
        alerts = AlertRepository(database.session_factory)
        storage = S3FileStorage(client=client, bucket=S3_BUCKET)
        analyzer = FileAnalyzer(storage)
        processor = FileProcessor(
            repository=files, storage=storage, analyzer=analyzer, alerts=alerts
        )
        WorkerTask._worker = Worker(processor=processor, runner=runner, resources=resources)
    except BaseException:
        with runner:
            runner.run(resources.aclose())
        raise


def shutdown_worker(**kwargs: object) -> None:
    worker = WorkerTask._worker
    WorkerTask._worker = None
    if worker is not None:
        worker.close()
