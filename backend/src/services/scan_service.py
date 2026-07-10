from dataclasses import dataclass
from pathlib import Path

from src.core.config import MAX_CLEAN_FILE_SIZE, SUSPICIOUS_EXTENSIONS
from src.models import StoredFile


@dataclass
class ScanResult:
    scan_status: str
    scan_details: str
    requires_attention: bool


def run_threat_scan(file_item: StoredFile) -> ScanResult:
    reasons: list[str] = []
    extension = Path(file_item.original_name).suffix.lower()

    if extension in SUSPICIOUS_EXTENSIONS:
        reasons.append(f"suspicious extension {extension}")

    if file_item.size > MAX_CLEAN_FILE_SIZE:
        reasons.append("file is larger than 10 MB")

    if extension == ".pdf" and file_item.mime_type not in {"application/pdf", "application/octet-stream"}:
        reasons.append("pdf extension does not match mime type")

    return ScanResult(
        scan_status="suspicious" if reasons else "clean",
        scan_details=", ".join(reasons) if reasons else "no threats found",
        requires_attention=bool(reasons),
    )
