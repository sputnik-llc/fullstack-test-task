import codecs
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import StrEnum

from src.domain.scan_rules import FileFacts

PDF_PAGE_MARKER = b"/Type /Page"

LINE_BREAKS = tuple(
    chr(code)
    for code in (
        0x0A,  # перевод строки, \n
        0x0B,  # вертикальная табуляция, \v
        0x0C,  # перевод страницы, \f
        0x0D,  # возврат каретки, \r
        0x1C,  # разделитель файлов
        0x1D,  # разделитель групп
        0x1E,  # разделитель записей
        0x85,  # NEL, следующая строка
        0x2028,  # разделитель строк
        0x2029,  # разделитель абзацев
    )
)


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


def compute_content_stats(chunks: Iterable[bytes], kind: ContentKind) -> ContentStats:
    if kind is ContentKind.TEXT:
        return _text_stats(chunks)
    if kind is ContentKind.PDF:
        return _pdf_stats(chunks)
    return ContentStats()


def _text_stats(chunks: Iterable[bytes]) -> ContentStats:
    line_count = 0
    char_count = 0
    unfinished_line = ""

    for text in _decode(chunks):
        char_count += len(text)
        if not text:
            continue

        lines = (unfinished_line + text).splitlines(keepends=True)
        unfinished_line = ""
        if _may_continue_in_next_chunk(lines[-1]):
            unfinished_line = lines.pop()

        line_count += len(lines)

    if unfinished_line:
        line_count += 1

    return ContentStats(line_count=line_count, char_count=char_count)


def _decode(chunks: Iterable[bytes]) -> Iterator[str]:
    decoder = codecs.getincrementaldecoder("utf-8")(errors="ignore")
    for chunk in chunks:
        yield decoder.decode(chunk)
    yield decoder.decode(b"", final=True)


def _may_continue_in_next_chunk(line: str) -> bool:
    if not line.endswith(LINE_BREAKS):
        return True

    return line.endswith("\r")


def _pdf_stats(chunks: Iterable[bytes]) -> ContentStats:
    overlap = len(PDF_PAGE_MARKER) - 1
    page_count = 0
    tail = b""

    for chunk in chunks:
        window = tail + chunk
        page_count += window.count(PDF_PAGE_MARKER)
        tail = window[-overlap:]

    return ContentStats(pdf_page_count=page_count)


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
