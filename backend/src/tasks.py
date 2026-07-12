from typing import Annotated

from taskiq_dependencies import Depends
from taskiq_redis import RedisAsyncResultBackend
from taskiq_redis import RedisStreamBroker

from commons.email_client import EmailClient
from commons.storage import MinioStorage
from config.configs import redis_settings
from databases.pg import get_async_session
from repositories.alert import AlertRepository
from repositories.file import FileRepository
from services.file import FileService

broker = RedisStreamBroker(
    url=redis_settings.REDIS_URL, queue_name="file:queue"
).with_result_backend(
    RedisAsyncResultBackend(redis_url=redis_settings.REDIS_URL)
)


async def file_service() -> FileService:
    async for session in get_async_session():
        file_repository = FileRepository(session=session)
        alert_reposiotry = AlertRepository(session=session)
        storage = MinioStorage()
        email_client = EmailClient()
        return FileService(
            repository=file_repository,
            storage=storage,
            alert_reposiotry=alert_reposiotry,
            email_client=email_client,
        )


TaskiqFileServiceDepends = Annotated[FileService, Depends(file_service)]


@broker.task(task_name="file_task")
async def file_process_task(
    file_id: int, service: TaskiqFileServiceDepends
) -> None:
    await service.file_processed_task(file_id=file_id)
