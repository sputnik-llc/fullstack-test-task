"""Pure scanning / metadata rules.

No database, no async, no FastAPI — just plain functions over primitive
inputs. That makes the threat-detection logic trivially unit-testable and
reusable from anywhere (the worker, tests, a future CLI).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

SUSPICIOUS_EXTENSIONS = frozenset({".exe", ".bat", ".cmd", ".sh", ".js"})
# A .pdf that claims a non-pdf mime type is suspicious — unless the client left
# it at the generic octet-stream fallback.
PDF_ALLOWED_MIME = frozenset({"application/pdf", "application/octet-stream"})


def detect_threats(*, extension: str, size: int, mime_type: str, size_threshold: int) -> list[str]:
    """Return human-readable reasons a file is suspicious (empty = clean)."""
    reasons: list[str] = []
    if extension in SUSPICIOUS_EXTENSIONS:
        reasons.append(f"suspicious extension {extension}")
    if size > size_threshold:
        reasons.append("file is larger than 10 MB")
    if extension == ".pdf" and mime_type not in PDF_ALLOWED_MIME:
        reasons.append("pdf extension does not match mime type")
    return reasons


def summarize(reasons: list[str]) -> tuple[str, str, bool]:
    """Map a list of reasons to ``(scan_status, scan_details, requires_attention)``."""
    if reasons:
        return "suspicious", ", ".join(reasons), True
    return "clean", "no threats found", False


def _read_bounded(path: Path, limit: int) -> bytes:
    """Read up to ``limit`` bytes — keeps metadata extraction memory-bounded."""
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
    """Build the metadata dict stored on the file row.

    Same fields as the original implementation, but file reads are capped at
    ``read_limit`` bytes so a multi-GB text/pdf cannot exhaust memory.
    """
    metadata: dict[str, Any] = {
        "extension": extension,
        "size_bytes": size,
        "mime_type": mime_type,
    }

    if mime_type.startswith("text/"):
        text = _read_bounded(stored_path, read_limit).decode("utf-8", errors="ignore")
        # Match the original ``splitlines()``/``len()`` semantics on the (bounded) content.
        metadata["line_count"] = text.count("\n") + (1 if text and not text.endswith("\n") else 0)
        metadata["char_count"] = len(text)
    elif mime_type == "application/pdf":
        head = _read_bounded(stored_path, read_limit)
        metadata["approx_page_count"] = max(head.count(b"/Type /Page"), 1)

    return metadata
