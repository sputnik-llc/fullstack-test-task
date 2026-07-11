from __future__ import annotations

import asyncio
import logging
from collections.abc import Coroutine
from typing import Any

from celery.exceptions import MaxRetriesExceededError

from src.db.session import worker_session_scope
from src.settings import get_settings
from src.use_cases.pipeline import run_file_pipeline
from src.worker.app import celery_app

logger = logging.getLogger(__name__)


def _run_async(coro: Coroutine[Any, Any, Any]) -> Any:
    """Выполнить coroutine в отдельном event loop worker-процесса."""
    return asyncio.run(coro)


@celery_app.task(
    bind=True,
    name="jobs.process_uploaded_file",
    max_retries=3,
    default_retry_delay=5,
)
def process_uploaded_file(self, file_id: str) -> None:
    """
    Celery-задача единого pipeline обработки загруженного файла.

    Args:
        file_id: UUID файла в таблице files.

    Notes:
        При transient-ошибках — exponential backoff retry.
        После исчерпания retries помечает файл failed и пишет critical alert.
    """
    settings = get_settings()

    async def _body() -> None:
        async with worker_session_scope(settings=settings) as session:
            await run_file_pipeline(session=session, file_id=file_id)

    try:
        _run_async(_body())
    except Exception as exc:
        logger.error(
            "worker task failed file_id=%s attempt=%s reason=%s",
            file_id,
            self.request.retries,
            exc,
            exc_info=True,
        )
        try:
            raise self.retry(
                exc=exc,
                countdown=settings.worker_retry_backoff_seconds * (2 ** self.request.retries),
                max_retries=settings.worker_max_retries,
            )
        except MaxRetriesExceededError:
            logger.error(
                "worker retries exhausted file_id=%s action=mark_failed",
                file_id,
                exc_info=True,
            )

            async def _fail() -> None:
                from src.data import alerts as alerts_data
                from src.data import files as files_data

                async with worker_session_scope(settings=settings) as session:
                    await files_data.update_pipeline_fields(
                        session=session,
                        file_id=file_id,
                        processing_status="failed",
                        scan_status="failed",
                        scan_details="processing failed after retries",
                    )
                    if not await alerts_data.alert_exists_for_file(
                        session=session, file_id=file_id
                    ):
                        await alerts_data.insert_alert(
                            session=session,
                            file_id=file_id,
                            level="critical",
                            message="File processing failed",
                        )
                    await session.commit()

            try:
                _run_async(_fail())
            except Exception:
                logger.error(
                    "failed to mark file failed file_id=%s",
                    file_id,
                    exc_info=True,
                )


def enqueue_file_pipeline(*, file_id: str) -> None:
    """Поставить process_uploaded_file в очередь Celery."""
    process_uploaded_file.delay(file_id)
