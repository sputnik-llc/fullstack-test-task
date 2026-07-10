from typing import final, override

from fastapi import HTTPException
from starlette import status

from core.files.repository import FilesRepository
from services.api.common.services import BaseService
from services.api.files.schemas import FileItem


@final
class GetFileService(BaseService):
    @override
    async def execute(self, file_id: str) -> FileItem:
        repository = FilesRepository(self.session)
        file_item = await repository.get(file_id)
        if not file_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="File not found"
            )
        return FileItem.model_validate(file_item)
