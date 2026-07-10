from dataclasses import dataclass
from pathlib import Path

from src.core.config import STORAGE_DIR
from src.models import StoredFile


@dataclass
class MetadataResult:
    metadata_json: dict | None
    processing_status: str
    scan_status: str | None = None
    scan_details: str | None = None


def extract_metadata(file_item: StoredFile) -> MetadataResult:
    stored_path = STORAGE_DIR / file_item.stored_name
    if not stored_path.exists():
        return MetadataResult(
            metadata_json=None,
            processing_status="failed",
            scan_status=file_item.scan_status or "failed",
            scan_details="stored file not found during metadata extraction",
        )

    metadata: dict = {
        "extension": Path(file_item.original_name).suffix.lower(),
        "size_bytes": file_item.size,
        "mime_type": file_item.mime_type,
    }

    if file_item.mime_type.startswith("text/"):
        content = stored_path.read_text(encoding="utf-8", errors="ignore")
        metadata["line_count"] = len(content.splitlines())
        metadata["char_count"] = len(content)
    elif file_item.mime_type == "application/pdf":
        content = stored_path.read_bytes()
        metadata["approx_page_count"] = max(content.count(b"/Type /Page"), 1)

    return MetadataResult(metadata_json=metadata, processing_status="processed")
