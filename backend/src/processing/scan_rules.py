from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ScanResult:
    status: str
    details: str
    requires_attention: bool


def scan_file(original_name: str, mime_type: str, size: int) -> ScanResult:
    reasons: list[str] = []
    extension = Path(original_name).suffix.lower()

    if extension in {".exe", ".bat", ".cmd", ".sh", ".js"}:
        reasons.append(f"suspicious extension {extension}")

    if size > 10 * 1024 * 1024:
        reasons.append("file is larger than 10 MB")

    if extension == ".pdf" and mime_type not in {
        "application/pdf",
        "application/octet-stream",
    }:
        reasons.append("pdf extension does not match mime type")

    return ScanResult(
        status="suspicious" if reasons else "clean",
        details=", ".join(reasons) if reasons else "no threats found",
        requires_attention=bool(reasons),
    )