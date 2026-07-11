import asyncio
from anyio import to_thread
import mimetypes
from pathlib import Path
from uuid import uuid4, UUID
import logging

from pydantic import BaseModel, Field
from fastapi import HTTPException, UploadFile, status, Depends, BackgroundTasks
from fastapi.responses import FileResponse
from src.repositories import AlertsSqlRepository, FileDirRepository, StroedFileSqlRepository
from src.schemas import FileItem, FileCreateRequest, FileUpdateRequest, MetadataSchema

from src.models import Alert, StoredFile, ProcessingStatus, AlertLevel
from src.enums import FileExtention, MimeType, ScanStatus


class TasksService:
    SIZE_10_MB = 10 * 1024 * 1024

    def __init__(
        self,
        file_db_repository: StroedFileSqlRepository,
        alert_db_repository: AlertsSqlRepository,
        file_dir_repository: FileDirRepository,
    ):
        self._file_db_repo = file_db_repository
        self._alert_db_repo = alert_db_repository
        self._file_dir_repo = file_dir_repository

    def _ensure_reasons(self, file_db: StoredFile) -> list[str]:
        reasons: list[str] = []
        extention = Path(file_db.original_name).suffix.lower()

        if extention in {
            FileExtention.exe,
            FileExtention.bat,
            FileExtention.cmd,
            FileExtention.sh,
            FileExtention.js,
        }:
            reasons.append(f"suspicious extension {extention}")

        if extention == FileExtention.pdf and file_db.mime_type not in {MimeType.pdf, MimeType.octet_stream}:
            reasons.append("pdf extension does not match mime type")

        if file_db.size > self.SIZE_10_MB:
            reasons.append("file is larger than 10 MB")

        return reasons

    async def scan_file_for_threats(self, file_id: UUID) -> bool:
        logging.debug("run scan file process")

        NO_THREADS_MSG = "no threats found"

        file_db: StoredFile = await self._file_db_repo.get_by_id(file_id)
        if not file_db:
            logging.critical(f'File {file_id=} not in db')
            return False

        reasons = self._ensure_reasons(file_db)

        file_db.processing_status = ProcessingStatus.processing

        if reasons:
            file_db.scan_status = ScanStatus.suspicious
            file_db.scan_details = ", ".join(reasons)
            file_db.requires_attention = True
        else:
            file_db.scan_status = ScanStatus.clean
            file_db.scan_details = NO_THREADS_MSG
            file_db.requires_attention = False

        await self._file_db_repo.add(file_db)
        logging.debug(f"Update {StoredFile.__name__} {file_id=} by reasons")

        return True

    @staticmethod
    def _sync_ensure_text_metadata(metadata: MetadataSchema, content: str) -> None:
        """Данные функи блокирующие и поэтому я запускаю их в to_thread"""
        metadata.line_count = len(content.splitlines())
        metadata.char_count = len(content)

    @staticmethod
    def _sync_ensuer_pdf_metadata(metadata: MetadataSchema, bcontent: bytes) -> None:
        """Данные функи блокирующие и поэтому я запускаю их в to_thread"""
        metadata.approx_page_count = max(bcontent.count(b"/Type /Page"), 1)

    async def extract_file_metadata(self, file_id: UUID) -> bool:
        logging.debug("run extract file metadata")

        file_db: StoredFile = await self._file_db_repo.get_by_id(file_id)

        if not file_db:
            logging.critical(f'File {file_id=} not in db')
            return False

        file_path: Path = await asyncio.to_thread(self._file_dir_repo.get, file_db.stored_name)

        if not file_path:
            logging.critical(f'File {file_id=} not in dir')
            file_db.processing_status = ProcessingStatus.failed
            file_db.scan_status = file_db.scan_status or ScanStatus.failed
            file_db.scan_details = "stored file not found during metadata extraction"
        else:
            metadata = MetadataSchema(
                extension=Path(file_db.original_name).suffix.lower(),
                size_bytes=file_db.size,
                mime_type=file_db.mime_type,
            )

            if file_db.mime_type.startswith("text/"):
                content = await asyncio.to_thread(self._file_dir_repo.get_content, file_db.stored_name)
                await asyncio.to_thread(self._sync_ensure_text_metadata, metadata, content)
            elif file_db.mime_type == MimeType.pdf:
                bcontent = await asyncio.to_thread(self._file_dir_repo.get_bytes, file_db.stored_name)
                await asyncio.to_thread(self._sync_ensuer_pdf_metadata, metadata, bcontent)

            file_db.metadata_json = metadata.model_dump(exclude_none=True)
            file_db.processing_status = ProcessingStatus.processed

        await self._file_db_repo.add(file_db)
        logging.debug(f"Update {StoredFile.__name__} {file_id=} by metadata")

        return True

    async def send_file_alert(self, file_id: UUID) -> bool:
        logging.debug("run send file alert")

        file_db: StoredFile = await self._file_db_repo.get_by_id(file_id)
        if not file_db:
            logging.critical(f'File {file_id=} not in db')
            return False

        if file_db.processing_status == ProcessingStatus.failed:
            level = AlertLevel.critical
            message = "File processing failed"
        elif file_db.requires_attention:
            level = AlertLevel.warning
            message = f"File requires attention: {file_db.scan_details}"
        else:
            level = AlertLevel.info
            message = "File processed successfully"

        alert = Alert(file_id=file_id, level=level, message=message)
        await self._alert_db_repo.add(alert)
        logging.debug(f"Create {Alert.__name__} {file_id=} in db")

        return True


class CreateFileSchema(BaseModel):
    id: UUID
    title: str = Field(max_length=255)
    stored_name: str = Field(max_length=255)
    original_name: str = Field(max_length=255)
    mime_type: str = Field(max_length=255)
    size: int
    processing_status: ProcessingStatus = ProcessingStatus.uploaded


class FileService:

    def __init__(
        self,
        background_task: BackgroundTasks,
        stored_file_sql_repository: StroedFileSqlRepository = Depends(),
        file_repostiory: FileDirRepository = Depends(FileDirRepository.as_depends),
    ):
        self._bg_task = background_task
        self._db_repo = stored_file_sql_repository
        self._file_dir_repo = file_repostiory

    async def _get_db_file(self, file_id: UUID) -> StoredFile:
        db_file = await self._db_repo.get_by_id(file_id)

        if not db_file:
            logging.warning(f'Obj {StoredFile.__name__} {file_id=} is not in db')
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="file not found")

        logging.debug(f'Obj {type(db_file).__name__} {db_file.id=} was retrieved from db')
        return db_file

    async def _get_file_path(self, db_file: StoredFile) -> Path:
        file_path = await to_thread.run_sync(self._file_dir_repo.get, db_file.stored_name)

        if not file_path:
            id = db_file.id
            original_name = db_file.original_name
            stored_name = db_file.stored_name
            logging.critical(f'Stored file {id=} {original_name=} {stored_name=} not found')
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")

        logging.debug(f'Obj {type(db_file).__name__} {db_file.id=} {file_path=} was retrieved from dir')
        return file_path

    def _validate_content_file(self, content: bytes):
        if not content:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File is empty")

    @staticmethod
    def _get_mime_type(content_type: str, stored_name: str) -> str:
        return content_type or mimetypes.guess_type(stored_name)[0] or MimeType.octet_stream

    async def list(self) -> list[FileItem]:
        db_files = await self._db_repo.list()
        logging.debug(f'Objs {StoredFile.__name__} {len(db_files)} was retrieved from db')
        return list(map(FileItem.model_validate, db_files))

    async def get(self, file_id: UUID) -> FileItem:
        db_file = await self._get_db_file(file_id)
        return FileItem.model_validate(db_file)

    async def create(self, payload: FileCreateRequest, file: UploadFile) -> FileItem:
        content = await file.read()
        self._validate_content_file(content)
        logging.debug('File content from response was read')

        file_id = uuid4()
        filename = file.filename or ""
        suffix = Path(filename).suffix.lower()
        storage_name = f"{file_id}{suffix}"

        mk_file_schema = CreateFileSchema(
            id=file_id,
            title=payload.title,
            original_name=filename or storage_name,
            stored_name=storage_name,
            mime_type=self._get_mime_type(file.content_type, storage_name),
            size=len(content),
        )
        db_file = StoredFile(**mk_file_schema.model_dump())

        create_file_dir_coro = to_thread.run_sync(self._file_dir_repo.create, mk_file_schema.stored_name, content)

        async with asyncio.TaskGroup() as tg:
            tg.create_task(self._db_repo.add(db_file), name="mk_file_db")
            tg.create_task(create_file_dir_coro, name="mk_file_dir")

        logging.debug(f'Obj {type(db_file).__name__} {db_file.id=} was created in db and write in dir')

        return FileItem.model_validate(db_file)

    async def update(self, file_id: UUID, payload: FileUpdateRequest) -> FileItem:
        db_file = await self._get_db_file(file_id)

        db_file.title = payload.title

        await self._db_repo.add(db_file)
        logging.debug(f'Obj {type(db_file).__name__} {db_file.id=} was updated in db')

        return FileItem.model_validate(db_file)

    async def delete(self, file_id: UUID) -> None:
        db_file = await self._get_db_file(file_id)
        await self._get_file_path(db_file)

        await self._db_repo.remove(db_file)

        self._bg_task.add_task(self._file_dir_repo.remove, db_file.stored_name)
        logging.debug(f'Obj {type(db_file).__name__} {db_file.id=} was deleted in db and from dir')

    async def download(self, file_id: UUID) -> FileItem:
        db_file = await self._get_db_file(file_id)
        file_path = await self._get_file_path(db_file)
        return FileResponse(
            path=file_path,
            media_type=db_file.mime_type,
            filename=db_file.original_name,
        )


class ListAlertService:

    def __init__(self, repository: AlertsSqlRepository = Depends()):
        self._repo = repository

    async def execute(self) -> list[Alert]:
        result = await self._repo.list()
        logging.debug(f'{Alert.__name__} {len(result)=} was retrieved from db')
        return result
