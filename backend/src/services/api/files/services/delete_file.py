from typing import final, override

from fastapi import HTTPException, status

from app_settings import settings
from core.files.repository import FilesRepository
from services.api.common.services import BaseService


@final
class DeleteFileService(BaseService):
    @override
    async def execute(self, file_id: str) -> None:
        repository = FilesRepository(session=self.session)
        file_item = await repository.get(pk=file_id)
        if file_item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="File not found"
            )

        stored_path = settings.storage.files_dir / file_item.stored_name
        await repository.delete(pk=file_id)
        stored_path.unlink(missing_ok=True)
