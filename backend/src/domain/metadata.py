from dataclasses import dataclass
from enum import StrEnum

from src.domain.scan_rules import FileFacts


class ContentKind(StrEnum):
    TEXT = "text"
    PDF = "pdf"
    OTHER = "other"


def detect_content_kind(mime_type: str) -> ContentKind:
    if mime_type.startswith("text/"):
        return ContentKind.TEXT
    if mime_type == "application/pdf":
        return ContentKind.PDF
    return ContentKind.OTHER


@dataclass(frozen=True, slots=True)
class ContentStats:

    line_count: int | None = None
    char_count: int | None = None
    pdf_page_count: int | None = None


def build_metadata(facts: FileFacts, stats: ContentStats) -> dict[str, object]:
    metadata: dict[str, object] = {
        "extension": facts.extension,
        "size_bytes": facts.size,
        "mime_type": facts.mime_type,
    }

    kind = detect_content_kind(facts.mime_type)
    if kind is ContentKind.TEXT:
        metadata["line_count"] = stats.line_count
        metadata["char_count"] = stats.char_count
    elif kind is ContentKind.PDF:
        metadata["approx_page_count"] = max(stats.pdf_page_count or 0, 1)

    return metadata
