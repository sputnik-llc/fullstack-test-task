from sqlalchemy.exc import OperationalError

from src.db.session import sync_session_factory
from src.services.pipeline_service import PipelineService
from src.storage.provider import get_storage
from src.worker.celery_app import celery_app

TASK_OPTIONS = {
    "autoretry_for": (OperationalError,),
    "retry_backoff": True,
    "max_retries": 3,
}


def _pipeline(session) -> PipelineService:
    return PipelineService(session=session, storage=get_storage())


@celery_app.task(name="files.scan", **TASK_OPTIONS)
def scan_file_for_threats(file_id: str) -> None:
    with sync_session_factory() as session:
        _pipeline(session).scan(file_id)


@celery_app.task(name="files.extract_metadata", **TASK_OPTIONS)
def extract_file_metadata(file_id: str) -> None:
    with sync_session_factory() as session:
        _pipeline(session).extract_metadata(file_id)


@celery_app.task(name="files.create_alert", **TASK_OPTIONS)
def create_file_alert(file_id: str) -> None:
    with sync_session_factory() as session:
        _pipeline(session).create_alert(file_id)
