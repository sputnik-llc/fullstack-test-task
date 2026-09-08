from typing import ClassVar

from celery import Task

from app.config import DB_URL, STORAGE_DIR
from app.db.database import Database
from app.repositories.alerts import AlertRepository
from app.repositories.files import FileRepository
from app.services.analyzer import FileAnalyzer
from app.services.file_alerts import FileAlertProcessor
from app.services.processor import FileProcessor
from app.storage.local import LocalFileStorage
from app.worker.worker import Worker


class WorkerTask(Task):
    abstract = True
    _worker: ClassVar[Worker | None] = None

    @property
    def worker(self) -> Worker:
        worker = WorkerTask._worker
        if worker is None:
            raise RuntimeError("Worker is not initialized: initialize_worker must run at process startup")
        return worker


def initialize_worker(**kwargs: object) -> None:
    if WorkerTask._worker is not None:
        return

    database = Database(DB_URL)
    files = FileRepository(database.session_factory)
    alerts = AlertRepository(database.session_factory)
    storage = LocalFileStorage(STORAGE_DIR)
    analyzer = FileAnalyzer(storage)
    processor = FileProcessor(repository=files, storage=storage, analyzer=analyzer)
    alert_processor = FileAlertProcessor(files=files, alerts=alerts)
    WorkerTask._worker = Worker(database=database, processor=processor, alerts=alert_processor)


def shutdown_worker(**kwargs: object) -> None:
    worker = WorkerTask._worker
    WorkerTask._worker = None
    if worker is not None:
        worker.close()
