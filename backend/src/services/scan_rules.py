from pathlib import Path

SUSPICIOUS_EXTENSIONS = {".exe", ".bat", ".cmd", ".sh", ".js"}
MAX_SIZE_BYTES = 10 * 1024 * 1024


def evaluate_scan(original_name: str, size: int, mime_type: str) -> tuple[str, str, bool]:
    """Pure scan logic → (scan_status, scan_details, requires_attention).

    Extracted verbatim from the pipeline so the rules can be unit-tested in
    isolation; behaviour is identical to the original inline checks.
    """
    reasons: list[str] = []
    extension = Path(original_name).suffix.lower()

    if extension in SUSPICIOUS_EXTENSIONS:
        reasons.append(f"suspicious extension {extension}")

    if size > MAX_SIZE_BYTES:
        reasons.append("file is larger than 10 MB")

    if extension == ".pdf" and mime_type not in {
        "application/pdf",
        "application/octet-stream",
    }:
        reasons.append("pdf extension does not match mime type")

    if reasons:
        return "suspicious", ", ".join(reasons), True
    return "clean", "no threats found", False
