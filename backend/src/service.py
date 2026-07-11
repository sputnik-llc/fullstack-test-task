import mimetypes
from pathlib import Path
from uuid import uuid4
from fastapi import UploadFile

from src.models import Alert, StoredFile
from src.repository import FileRepository, AlertRepository
from src.storage import storage_manager


class FileService:
    def __init__(self, file_repo: FileRepository, alert_repo: AlertRepository):
        self.file_repo = file_repo
        self.alert_repo = alert_repo

    async def list_files(self):
        return await self.file_repo.list_all()

    async def list_alerts(self):
        return await self.alert_repo.list_all()

    async def get_file(self, file_id: str) -> StoredFile | None:
        return await self.file_repo.get_by_id(file_id)

    async def create_file(self, title: str, upload_file: UploadFile) -> StoredFile:
        file_id = str(uuid4())
        suffix = Path(upload_file.filename or "").suffix
        stored_name = f"{file_id}{suffix}"
        
        size = await storage_manager.save_file(upload_file, stored_name)

        file_item = StoredFile(
            id=file_id,
            title=title,
            original_name=upload_file.filename or stored_name,
            stored_name=stored_name,
            mime_type=upload_file.content_type or mimetypes.guess_type(stored_name)[0] or "application/octet-stream",
            size=size,
            processing_status="uploaded",
        )
        return await self.file_repo.create(file_item)

    async def update_file(self, file_id: str, title: str) -> StoredFile | None:
        file_item = await self.file_repo.get_by_id(file_id)
        if not file_item:
            return None
        file_item.title = title
        return await self.file_repo.update(file_item)

    async def delete_file(self, file_id: str) -> bool:
        file_item = await self.file_repo.get_by_id(file_id)
        if not file_item:
            return False
        
        storage_manager.delete_file(file_item.stored_name)
        await self.file_repo.delete(file_item)
        return True

    async def get_file_path(self, file_id: str) -> tuple[StoredFile, Path] | None:
        file_item = await self.get_file(file_id)
        if not file_item:
            return None
        
        path = storage_manager.get_path(file_item.stored_name)
        if not path.exists():
            return None
            
        return file_item, path

    async def create_alert(self, file_id: str, level: str, message: str) -> Alert:
        alert = Alert(file_id=file_id, level=level, message=message)
        return await self.alert_repo.create(alert)
