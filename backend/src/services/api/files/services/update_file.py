from typing import final, override

from fastapi import HTTPException, status

from core.files.repository import FilesRepository
from services.api.common.services import BaseService
from services.api.files.schemas import FileItem


@final
class UpdateFileService(BaseService):
    @override
    async def execute(self, file_id: str, title: str) -> FileItem:
        repository = FilesRepository(self.session)
        file_item = await repository.update(file_id, {"title": title})
        if file_item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="File not found"
            )
        return FileItem.model_validate(file_item)
