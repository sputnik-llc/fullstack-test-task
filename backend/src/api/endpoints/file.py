from fastapi import APIRouter
from fastapi import status

from api.depends.app import FileDepends
from api.depends.app import FileServiceDepends
from api.endpoints import FileForm
from api.filters.file import FileFilterDepends
from constants.errors import ErrorCodes
from schemas import PaginationResponse
from schemas.file import FileBase
from schemas.file import FileResponse
from tasks import file_process_task
from utils.errors import errs

router = APIRouter()


@router.get(
    "/",
    status_code=status.HTTP_200_OK,
    response_model=PaginationResponse[FileResponse],
)
async def read_files(
    filter: FileFilterDepends, limit: int = 20, offset: int = 0
):
    return await filter.filter(limit=limit, offset=offset)


@router.get(
    "/{file_id}/",
    status_code=status.HTTP_200_OK,
    responses=(_file_not_found_err := errs(e404=ErrorCodes.FILE_NOT_FOUND)),
)
async def read_file(file: FileDepends):
    return file


@router.get(
    "/path/{file_id}/",
    status_code=status.HTTP_200_OK,
    responses=_file_not_found_err,
    response_model=None,
)
async def read_file_path(file: FileDepends):
    return file.stored_name


@router.delete(
    "/{file_id}/",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=errs(
        e404=ErrorCodes.FILE_NOT_FOUND, e400=ErrorCodes.ERROR_REMOVE_FILE
    ),
)
async def remove_file(file: FileDepends, service: FileServiceDepends):
    return await service.remove_file(file=file)


@router.post(
    "/",
    responses=errs(
        e400=[ErrorCodes.ERROR_SAVE_FILE, ErrorCodes.FILE_IS_EMPTY]
    ),
)
async def create_file(file: FileForm, name: str, service: FileServiceDepends):
    file = await service.create(file=file, name=name)
    await file_process_task.kiq(file_id=file.id)
    return file


@router.patch(
    "/{file_id}/",
    status_code=status.HTTP_200_OK,
    responses=_file_not_found_err,
)
async def update_file(
    schema: FileBase, service: FileServiceDepends, file: FileDepends
):
    return await service.repository.update(
        db_obj=file.id, update_data=schema, ecxclude_unset=True
    )


@router.get(
    "/{file_id}/",
    status_code=status.HTTP_200_OK,
    response_model=None,
    responses=_file_not_found_err,
)
async def download_file(file: FileDepends, service: FileServiceDepends):
    return await service.download_file(file=file)
