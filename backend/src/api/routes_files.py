from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import db_session
from src.dto.common import file_id_path
from src.dto.files import FileItem, FileUpdate
from src.use_cases import files as files_uc
from src.worker.jobs import enqueue_file_pipeline

router = APIRouter(tags=["files"])


@router.get(
    "/files",
    response_model=list[FileItem],
    summary="Список файлов",
    description="Возвращает файлы, отсортированные по дате создания (новые первыми). "
    "Поле stored_name не отдаётся.",
    responses={
        200: {"description": "Список файлов"},
    },
)
async def list_files_view(session: AsyncSession = Depends(db_session)) -> list[FileItem]:
    """Получить список всех загруженных файлов."""
    return await files_uc.list_files(session=session)


@router.post(
    "/files",
    response_model=FileItem,
    status_code=status.HTTP_201_CREATED,
    summary="Загрузить файл",
    description=(
        "Принимает multipart/form-data: title + file. "
        "Файл пишется потоково, создаётся запись со статусом uploaded, "
        "в очередь ставится фоновая обработка (scan → metadata → alert)."
    ),
    responses={
        201: {"description": "Файл принят"},
        400: {"description": "Пустой файл"},
        413: {"description": "Файл превышает MAX_UPLOAD_BYTES"},
        422: {"description": "Ошибка валидации входных данных"},
    },
)
async def create_file_view(
    title: str = Form(
        ...,
        min_length=1,
        max_length=255,
        description="Отображаемое название файла",
        examples=["Договор с подрядчиком"],
    ),
    file: UploadFile = File(..., description="Бинарное содержимое файла"),
    session: AsyncSession = Depends(db_session),
) -> FileItem:
    """Загрузить файл и поставить его в очередь обработки."""
    return await files_uc.create_file(
        session=session,
        title=title,
        upload_file=file,
        enqueue=enqueue_file_pipeline,
    )


@router.get(
    "/files/{file_id}",
    response_model=FileItem,
    summary="Получить файл по id",
    description="Возвращает метаданные файла без stored_name.",
    responses={
        200: {"description": "Файл найден"},
        404: {"description": "Файл не найден"},
        422: {"description": "Некорректный file_id"},
    },
)
async def get_file_view(
    file_id: str = Depends(file_id_path),
    session: AsyncSession = Depends(db_session),
) -> FileItem:
    """Получить карточку файла по UUID."""
    return await files_uc.get_file(session=session, file_id=file_id)


@router.patch(
    "/files/{file_id}",
    response_model=FileItem,
    summary="Обновить название файла",
    description="Обновляет только title. Остальные поля не изменяются.",
    responses={
        200: {"description": "Файл обновлён"},
        404: {"description": "Файл не найден"},
        422: {"description": "Ошибка валидации"},
    },
)
async def update_file_view(
    payload: FileUpdate,
    file_id: str = Depends(file_id_path),
    session: AsyncSession = Depends(db_session),
) -> FileItem:
    """Обновить title файла."""
    return await files_uc.update_file(session=session, file_id=file_id, title=payload.title)


@router.get(
    "/files/{file_id}/download",
    summary="Скачать файл",
    description="Отдаёт бинарное содержимое с Content-Disposition по original_name.",
    responses={
        200: {
            "description": "Содержимое файла",
            "content": {"application/octet-stream": {}},
        },
        404: {"description": "Запись или объект на диске не найдены"},
        422: {"description": "Некорректный file_id"},
    },
    response_class=FileResponse,
)
async def download_file_view(
    file_id: str = Depends(file_id_path),
    session: AsyncSession = Depends(db_session),
) -> FileResponse:
    """Скачать исходный файл с диска."""
    path, filename, mime_type = await files_uc.resolve_download(
        session=session,
        file_id=file_id,
    )
    return FileResponse(path=path, media_type=mime_type, filename=filename)


@router.delete(
    "/files/{file_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить файл",
    description="Удаляет объект с диска, запись files и связанные alerts (CASCADE).",
    responses={
        204: {"description": "Удалено"},
        404: {"description": "Файл не найден"},
        422: {"description": "Некорректный file_id"},
    },
)
async def delete_file_view(
    file_id: str = Depends(file_id_path),
    session: AsyncSession = Depends(db_session),
) -> Response:
    """Удалить файл и связанные алерты."""
    await files_uc.delete_file(session=session, file_id=file_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
