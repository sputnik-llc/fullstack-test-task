import mimetypes
from pathlib import Path
from typing import final, override
from uuid import uuid4

from celery import current_app
from fastapi import HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from app_settings import settings
from core.files.repository import FilesRepository
from services.api.common.services import BaseService
from services.api.files.schemas import FileItem
from services.api.files.utils import stream_to_disk
from services.celery.common.constants import PROCESS_FILE


@final
class CreateFileService(BaseService):
    @override
    async def execute(self, title: str, upload_file: UploadFile) -> FileItem:
        file_id = str(uuid4())
        suffix = Path(upload_file.filename or "").suffix
        stored_name = f"{file_id}{suffix}"
        stored_path = settings.storage.files_dir / stored_name

        size = await run_in_threadpool(
            stream_to_disk, upload_file, stored_path
        )
        if size == 0:
            stored_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="File is empty"
            )

        data = {
            "id": file_id,
            "title": title,
            "original_name": upload_file.filename or stored_name,
            "stored_name": stored_name,
            "mime_type": upload_file.content_type
            or mimetypes.guess_type(stored_name)[0]
            or "application/octet-stream",
            "size": size,
            "processing_status": "uploaded",
        }
        repository = FilesRepository(session=self.session)
        try:
            file_item = await repository.create(data=data)
        except Exception:
            stored_path.unlink(missing_ok=True)
            raise

        current_app.send_task(PROCESS_FILE, args=[file_item.id])
        return FileItem.model_validate(file_item)
