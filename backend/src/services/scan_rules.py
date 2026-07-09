from __future__ import annotations

from pathlib import Path
from typing import Any

SUSPICIOUS_EXTENSIONS = frozenset({".exe", ".bat", ".cmd", ".sh", ".js"})
PDF_ALLOWED_MIME = frozenset({"application/pdf", "application/octet-stream"})


def detect_threats(*, extension: str, size: int, mime_type: str, size_threshold: int) -> list[str]:
    reasons: list[str] = []
    if extension in SUSPICIOUS_EXTENSIONS:
        reasons.append(f"suspicious extension {extension}")
    if size > size_threshold:
        reasons.append("file is larger than 10 MB")
    if extension == ".pdf" and mime_type not in PDF_ALLOWED_MIME:
        reasons.append("pdf extension does not match mime type")
    return reasons


def summarize(reasons: list[str]) -> tuple[str, str, bool]:
    if reasons:
        return "suspicious", ", ".join(reasons), True
    return "clean", "no threats found", False


def _read_bounded(path: Path, limit: int) -> bytes:
    with path.open("rb") as fh:
        return fh.read(limit)


def extract_metadata(
    *,
    stored_path: Path,
    mime_type: str,
    size: int,
    extension: str,
    read_limit: int,
) -> dict[str, Any]:
    metadata: dict[str, Any] = {
        "extension": extension,
        "size_bytes": size,
        "mime_type": mime_type,
    }

    if mime_type.startswith("text/"):
        text = _read_bounded(stored_path, read_limit).decode("utf-8", errors="ignore")
        metadata["line_count"] = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
        metadata["char_count"] = len(text)
    elif mime_type == "application/pdf":
        head = _read_bounded(stored_path, read_limit)
        metadata["approx_page_count"] = max(head.count(b"/Type /Page"), 1)

    return metadata
