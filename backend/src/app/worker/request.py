import logging
from asyncio import Runner, timeout

from billiard.einfo import ExceptionInfo, ExceptionWithTraceback
from billiard.exceptions import WorkerLostError
from celery.worker.request import Request

from app.config import DB_URL
from app.db.database import Database
from app.repositories.files import FileRepository

logger = logging.getLogger(__name__)

FAILURE_UPDATE_TIMEOUT = 5


async def mark_file_failed(file_id: str) -> None:
    # Мы в родительском процессе: соединения погибшего ребёнка здесь не используем.
    database = Database(DB_URL)
    try:
        async with timeout(FAILURE_UPDATE_TIMEOUT):
            await FileRepository(database.session_factory).mark_processing_failed(file_id)
    finally:
        await database.close()


# Да, выглядит уродско. Для тестового оставляем как демонстрацию того, что гибель
# дочернего процесса тоже надо обрабатывать. Если умрёт и главный процесс Celery,
# этот код уже не поможет — для такого случая нужно отдельное восстановление.
class FileProcessingRequest(Request):
    def on_failure(
        self,
        exc_info: ExceptionInfo,
        send_failed_event: bool = True,
        return_ok: bool = False,
    ) -> None:
        try:
            super().on_failure(exc_info, send_failed_event, return_ok)
        finally:
            exc = exc_info.exception
            if isinstance(exc, ExceptionWithTraceback):
                exc = exc.exc
            if isinstance(exc, WorkerLostError):
                self._mark_file_failed()

    def _mark_file_failed(self) -> None:
        file_id = self.kwargs.get("file_id") if not self.args else self.args[0]
        context = {"task_id": self.id, "file_id": file_id}
        if not isinstance(file_id, str):
            logger.error("Cannot identify file after worker loss", extra={"event_data": context})
            return
        try:
            with Runner() as runner:
                runner.run(mark_file_failed(file_id))
        except Exception:
            logger.exception(
                "Failed to save file status after worker loss", extra={"event_data": context}
            )
