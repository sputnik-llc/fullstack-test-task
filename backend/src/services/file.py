import asyncio
from datetime import datetime
from io import BytesIO

from fastapi import UploadFile
from fastapi.responses import StreamingResponse
from pypdf import PdfReader

from commons.email_client import EmailClient
from commons.storage import MinioStorage
from config.configs import app_settings
from constants import AlertLevel
from constants import FileProcessingStatus
from constants import ScanStatus
from constants.errors import DomainError
from constants.errors import ErrorCodes
from models import StoredFile
from repositories.alert import AlertRepository
from repositories.file import FileRepository
from schemas.alert import AlertBase
from schemas.file import FileBase
from schemas.file import FileCreate
from utils.logger import logger


class FileService:
    def __init__(
        self,
        repository: FileRepository,
        storage: MinioStorage,
        alert_reposiotry: AlertRepository,
        email_client: EmailClient,
    ):
        self.email_client = email_client
        self.repository = repository
        self.storage = storage
        self.alert_reposiotry = alert_reposiotry

    async def remove_file(self, file: StoredFile) -> None:
        logger.info("Удаление файла")
        file_url = file.stored_name
        await self.repository.remove(obj_id=file.id)
        await self.storage.remove_file(file_url=file_url)

    async def create(self, file: UploadFile, name: str) -> StoredFile:
        logger.info("Созадние файла")
        content = await file.read()
        if not content:
            logger.warning("Файл пуcтой")
            raise DomainError(ErrorCodes.FILE_IS_EMPTY)

        return await self.repository.create(
            schema=FileCreate(
                title=name,
                original_name=file.filename,
                storage_name=await self.storage.upload_file(
                    file=file, folder="files"
                ),
                size=file.size,
                mime_type=file.content_type,
                processing_status=FileProcessingStatus.UPLOADED,
                scan_status=None,
                scan_details=None,
                metadata_json={},
                requires_attention=True,
            )
        )

    async def _check_validation(self, file: StoredFile) -> list[str]:
        logger.info("Валидация файла")
        reasons = []
        file_extend = file.stored_name.split(".")[-1]

        if file_extend in {"exe", "bat", "cmd", "sh", "js"}:
            reasons.append(f"suspicious extension {file}")

        if file.size > 10 * 1024 * 1024:
            reasons.append("file is larger than 10 MB")

        if file_extend == ".pdf" and file.mime_type not in {
            "application/pdf",
            "application/octet-stream",
        }:
            reasons.append("pdf extension does not match mime type")

        return reasons

    def _extract_metadata_from_bytes(
        self, file_bytes: bytes, mime_type: str
    ) -> dict:
        metadata = {}
        if mime_type.startswith("text/"):
            try:
                content = file_bytes.decode(encoding="utf-8", errors="ignore")
                metadata["line_count"] = len(content.splitlines())
                metadata["char_count"] = len(content)
            except Exception:
                metadata["line_count"] = 0
                metadata["char_count"] = 0

        elif mime_type == "application/pdf":
            try:
                reader = PdfReader(BytesIO(file_bytes))
                metadata["approx_page_count"] = len(reader.pages)
            except Exception:
                metadata["approx_page_count"] = 1
        return metadata

    async def _get_metadata(self, file: StoredFile) -> dict[str, str]:
        logger.info("Получение метаданных файла")
        file_stream: BytesIO = await self.storage.get_file(
            file_url=file.stored_name
        )
        file_bytes: bytes = file_stream.getvalue()
        file_stream.close()
        loop = asyncio.get_running_loop()
        metadata = await loop.run_in_executor(
            None, self._extract_metadata_from_bytes, file_bytes, file.mime_type
        )
        return metadata

    def _get_alert_level(self, reasons: list[str]) -> AlertLevel:
        match len(reasons):
            case 1:
                return AlertLevel.INFO

            case 2:
                return AlertLevel.WARNING

            case 3:
                return AlertLevel.CRITICAL

    async def file_processed_task(self, file_id: int) -> None:
        logger.info("Обработка файла")
        if file := await self.repository.get_by_id(obj_id=file_id):
            reasons = await self._check_validation(file=file)
            metadata = await self._get_metadata(file=file)
            scan_details = (
                ", ".join(reasons) if reasons else "no threats found"
            )

            if reasons:
                alert_level = self._get_alert_level(reasons=reasons)
                await self.alert_reposiotry.create(
                    schema=AlertBase(
                        file_id=file_id,
                        level=alert_level,
                        message=scan_details,
                    ),
                    commit=False,
                )
                await self._send_alert(
                    alert_level=alert_level, message=scan_details
                )

            await self.repository.update(
                db_obj=file_id,
                update_data=FileBase(
                    processing_status=FileProcessingStatus.PROCESSED,
                    scan_status=ScanStatus.FAILED
                    if reasons
                    else ScanStatus.SUCCESS,
                    scan_details=scan_details,
                    metadata_json=metadata,
                    updated_at=datetime.now(),
                ),
                commit=False,
            )
            await self.repository.session.commit()

    async def _send_alert(self, alert_level: AlertLevel, message: str):
        await self.email_client.send_mail(
            recipients=[app_settings.ALERT_EMAIL],
            template="alert.html",
            attachments=[],
            subject="Alert",
            template_body={"level": alert_level, "message": message},
        )

    async def download_file(self, file: StoredFile) -> StreamingResponse:
        logger.info("Скачивание файла")
        file_stream = await self.storage.get_file(file_url=file.stored_name)
        return StreamingResponse(
            content=file_stream,
            media_type=file.mime_type,
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{file.original_name}",  # noqa: E501
                "Content-Length": str(file.size),
            },
        )
