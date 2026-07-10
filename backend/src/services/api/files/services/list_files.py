from typing import final, override

from core.files.repository import FilesRepository
from services.api.common.services import BaseService
from services.api.files.schemas import FileItem


@final
class ListFilesService(BaseService):
    @override
    async def execute(self, limit: int, offset: int) -> list[FileItem]:
        repository = FilesRepository(self.session)
        files = await repository.list(limit=limit, offset=offset)
        return [FileItem.model_validate(file_item) for file_item in files]
