from typing import TYPE_CHECKING, final, override

from fastapi import HTTPException, status

from app_settings import settings
from core.files.repository import FilesRepository
from services.api.common.services import BaseService

if TYPE_CHECKING:
    from pathlib import Path

    from core.files.models import StoredFile


@final
class DownloadFileService(BaseService):
    @override
    async def execute(self, file_id: str) -> tuple[StoredFile, Path]:
        repository = FilesRepository(self.session)
        file_item = await repository.get(file_id)
        if file_item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="File not found"
            )

        stored_path = settings.storage.files_dir / file_item.stored_name
        if not stored_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Stored file not found",
            )

        return file_item, stored_path
