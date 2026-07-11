from dataclasses import dataclass
from pathlib import Path


SUSPICIOUS_EXTENSIONS = {".exe", ".bat", ".cmd", ".sh", ".js"}
SIZE_THRESHOLD_BYTES = 10 * 1024 * 1024
PDF_ALLOWED_MIME = {"application/pdf", "application/octet-stream"}


@dataclass(frozen=True, slots=True)
class ScanResult:
    """Результат эвристической проверки файла."""

    scan_status: str
    scan_details: str
    requires_attention: bool


def evaluate_scan(
    *,
    original_name: str,
    mime_type: str,
    size: int,
    size_threshold_bytes: int = SIZE_THRESHOLD_BYTES,
) -> ScanResult:
    """
    Применить baseline-правила проверки.

    Args:
        original_name: исходное имя файла (для extension).
        mime_type: заявленный MIME.
        size: размер в байтах.
        size_threshold_bytes: порог «большого» файла (по умолчанию 10 MiB).

    Returns:
        ScanResult со статусом clean/suspicious.
    """
    reasons: list[str] = []
    extension = Path(original_name).suffix.lower()

    if extension in SUSPICIOUS_EXTENSIONS:
        reasons.append(f"suspicious extension {extension}")

    if size > size_threshold_bytes:
        reasons.append("file is larger than 10 MB")

    if extension == ".pdf" and mime_type not in PDF_ALLOWED_MIME:
        reasons.append("pdf extension does not match mime type")

    if reasons:
        return ScanResult(
            scan_status="suspicious",
            scan_details=", ".join(reasons),
            requires_attention=True,
        )
    return ScanResult(
        scan_status="clean",
        scan_details="no threats found",
        requires_attention=False,
    )
