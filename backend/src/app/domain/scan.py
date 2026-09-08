from enum import StrEnum

MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024
SUSPICIOUS_EXTENSIONS = frozenset({".exe", ".bat", ".cmd", ".sh", ".js"})


class ScanStatus(StrEnum):
    SUSPICIOUS = "suspicious"
    CLEAN = "clean"
    FAILED = "failed"


class ScanReason(StrEnum):
    SUSPICIOUS_EXTENSION = "suspicious_extension"
    FILE_TOO_LARGE = "file_too_large"
    PDF_MIME_TYPE_MISMATCH = "pdf_mime_type_mismatch"
    STORED_FILE_NOT_FOUND = "stored_file_not_found"


SCAN_REASON_MESSAGES: dict[str, str] = {
    ScanReason.SUSPICIOUS_EXTENSION: "suspicious extension",
    ScanReason.FILE_TOO_LARGE: f"file is larger than {MAX_FILE_SIZE_BYTES / (1024 * 1024):g} MB",
    ScanReason.PDF_MIME_TYPE_MISMATCH: "pdf extension does not match mime type",
    ScanReason.STORED_FILE_NOT_FOUND: "stored file not found during metadata extraction",
}


def format_scan_reasons(reasons: list[str], extension: str) -> str:
    return ", ".join(
        f"{SCAN_REASON_MESSAGES[reason]} {extension}"
        if reason == ScanReason.SUSPICIOUS_EXTENSION
        else SCAN_REASON_MESSAGES.get(reason, reason)
        for reason in reasons
    )
