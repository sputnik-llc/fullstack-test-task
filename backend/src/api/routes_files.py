from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import db_session
from src.dto.common import file_id_path
from src.dto.files import FileItem, FileUpdate
from src.use_cases import files as files_uc
from src.worker.jobs import enqueue_file_pipeline

router = APIRouter(tags=["files"])


@router.get("/files", response_model=list[FileItem])
async def list_files_view(session: AsyncSession = Depends(db_session)) -> list[FileItem]:
    return await files_uc.list_files(session=session)


@router.post("/files", response_model=FileItem, status_code=201)
async def create_file_view(
    title: str = Form(..., min_length=1, max_length=255),
    file: UploadFile = File(...),
    session: AsyncSession = Depends(db_session),
) -> FileItem:
    return await files_uc.create_file(
        session=session,
        title=title,
        upload_file=file,
        enqueue=enqueue_file_pipeline,
    )


@router.get("/files/{file_id}", response_model=FileItem)
async def get_file_view(
    file_id: str = Depends(file_id_path),
    session: AsyncSession = Depends(db_session),
) -> FileItem:
    return await files_uc.get_file(session=session, file_id=file_id)


@router.patch("/files/{file_id}", response_model=FileItem)
async def update_file_view(
    payload: FileUpdate,
    file_id: str = Depends(file_id_path),
    session: AsyncSession = Depends(db_session),
) -> FileItem:
    return await files_uc.update_file(session=session, file_id=file_id, title=payload.title)


@router.get("/files/{file_id}/download")
async def download_file_view(
    file_id: str = Depends(file_id_path),
    session: AsyncSession = Depends(db_session),
) -> FileResponse:
    path, filename, mime_type = await files_uc.resolve_download(
        session=session,
        file_id=file_id,
    )
    return FileResponse(path=path, media_type=mime_type, filename=filename)


@router.delete("/files/{file_id}", status_code=204)
async def delete_file_view(
    file_id: str = Depends(file_id_path),
    session: AsyncSession = Depends(db_session),
) -> Response:
    await files_uc.delete_file(session=session, file_id=file_id)
    return Response(status_code=204)
