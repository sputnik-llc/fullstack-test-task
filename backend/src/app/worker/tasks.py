import logging

from app.worker.app import celery_app
from app.worker.retry import TASK_RETRY_OPTIONS
from app.worker.task import WorkerTask

logger = logging.getLogger(__name__)


@celery_app.task(base=WorkerTask, bind=True, **TASK_RETRY_OPTIONS)
def process_file(self: WorkerTask, file_id: str) -> None:
    self.worker.process_file(file_id)
