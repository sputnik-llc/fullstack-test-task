from app.worker.app import celery_app
from app.worker.retry import TASK_RETRY_OPTIONS
from app.worker.task import WorkerTask


@celery_app.task(base=WorkerTask, bind=True, **TASK_RETRY_OPTIONS)
def process_file(self: WorkerTask, file_id: str) -> None:
    if self.worker.process_file(file_id):
        send_file_alert.delay(file_id)


@celery_app.task(base=WorkerTask, bind=True, **TASK_RETRY_OPTIONS)
def send_file_alert(self: WorkerTask, file_id: str) -> None:
    self.worker.send_file_alert(file_id)
