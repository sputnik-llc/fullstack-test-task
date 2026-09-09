from pathlib import Path

from app.domain.scan import MAX_FILE_SIZE_BYTES, SUSPICIOUS_EXTENSIONS, ScanReason
from app.storage.s3 import S3FileStorage


class FileAnalyzer:
    def __init__(self, storage: S3FileStorage) -> None:
        self.storage = storage

    def scan(self, *, original_name: str, size: int, mime_type: str) -> list[str]:
        threats: list[str] = []
        extension = Path(original_name).suffix.lower()
        if extension in SUSPICIOUS_EXTENSIONS:
            threats.append(ScanReason.SUSPICIOUS_EXTENSION)
        if size > MAX_FILE_SIZE_BYTES:
            threats.append(ScanReason.FILE_TOO_LARGE)
        if extension == ".pdf" and mime_type not in {"application/pdf", "application/octet-stream"}:
            threats.append(ScanReason.PDF_MIME_TYPE_MISMATCH)
        return threats

    async def extract_metadata(
        self,
        key: str,
        *,
        original_name: str,
        size: int,
        mime_type: str,
    ) -> dict[str, str | int]:
        metadata: dict[str, str | int] = {
            "extension": Path(original_name).suffix.lower(),
            "size_bytes": size,
            "mime_type": mime_type,
        }
        if mime_type.startswith("text/"):
            text = (await self.storage.read_file(key)).decode("utf-8", errors="ignore")
            # Сохраняем нормализацию переводов строк, которую раньше выполнял read_text.
            text = text.replace("\r\n", "\n").replace("\r", "\n")
            metadata["line_count"] = len(text.splitlines())
            metadata["char_count"] = len(text)
        elif mime_type == "application/pdf":
            content = await self.storage.read_file(key)
            metadata["approx_page_count"] = max(content.count(b"/Type /Page"), 1)
        return metadata
