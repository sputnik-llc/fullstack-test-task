from dataclasses import dataclass
from pathlib import Path

from src.core.config import settings
from src.domain.enums import ScanStatus

PDF_ALLOWED_MIME_TYPES = frozenset({"application/pdf", "application/octet-stream"})
BYTES_IN_MB = 1024 * 1024


@dataclass(frozen=True, slots=True)
class FileFacts:
    original_name: str
    mime_type: str
    size: int

    @property
    def extension(self) -> str:
        return Path(self.original_name).suffix.lower()


@dataclass(frozen=True, slots=True)
class ScanResult:
    status: ScanStatus
    details: str
    requires_attention: bool


def scan(facts: FileFacts) -> ScanResult:
    reasons: list[str] = []

    if facts.extension in settings.suspicious_extensions:
        reasons.append(f"suspicious extension {facts.extension}")

    if facts.size > settings.large_file_threshold:
        reasons.append(f"file is larger than {settings.large_file_threshold // BYTES_IN_MB} MB")

    if facts.extension == ".pdf" and facts.mime_type not in PDF_ALLOWED_MIME_TYPES:
        reasons.append("pdf extension does not match mime type")

    if not reasons:
        return ScanResult(ScanStatus.CLEAN, "no threats found", requires_attention=False)

    return ScanResult(ScanStatus.SUSPICIOUS, ", ".join(reasons), requires_attention=True)
