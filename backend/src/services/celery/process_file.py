from celery import shared_task

from services.celery.common.constants import PROCESS_FILE
from services.celery.common.engine import worker_session_factory
from services.celery.common.services import FileService
from services.celery.common.utils import async_task


@shared_task(name=PROCESS_FILE)
@async_task
async def process_file(file_id: str) -> None:
    """Run the file-processing pipeline for the given file id."""
    async with worker_session_factory() as session:
        await FileService(session=session).process(file_id)
