from collections.abc import Iterator

import pytest

from src.domain.metadata import (
    PDF_PAGE_MARKER,
    ContentKind,
    ContentStats,
    build_metadata,
    compute_content_stats,
    detect_content_kind,
)
from src.domain.scan_rules import FileFacts

CHUNK_SIZES = (1, 2, 3, 5, 7, 1024)


def chunked(data: bytes, size: int) -> Iterator[bytes]:
    for start in range(0, len(data), size):
        yield data[start : start + size]


TEXT_CASES = {
    "пустой файл": "",
    "без перевода в конце": "abc",
    "с переводом в конце": "a\nb\nc\n",
    "CRLF": "a\r\nb\r\n",
    "одинокий CR в конце": "a\r",
    "кириллица": "привет\nмир\n",
    "смешанные разделители": "a\rb\nc\r\nd\vе\f",
    "разделитель абзацев U+2029": "a\u2029b",
    "только переводы строк": "\n\n\n",
}


@pytest.mark.parametrize("text", TEXT_CASES.values(), ids=list(TEXT_CASES))
@pytest.mark.parametrize("chunk_size", CHUNK_SIZES)
def test_text_stats_match_single_pass(text: str, chunk_size: int):
    """Потоковый подсчёт обязан совпадать с наивным однопроходным.

    Границы чанков не должны резать многобайтовые символы и пары CRLF.
    """
    data = text.encode("utf-8")

    stats = compute_content_stats(chunked(data, chunk_size), ContentKind.TEXT)

    assert stats.line_count == len(text.splitlines())
    assert stats.char_count == len(text)


@pytest.mark.parametrize("chunk_size", CHUNK_SIZES)
def test_pdf_marker_survives_chunk_boundary(chunk_size: int):
    data = b"%PDF\n/Type /Page xx /Type /Page\nend/Type /Page"

    stats = compute_content_stats(chunked(data, chunk_size), ContentKind.PDF)

    assert stats.pdf_page_count == data.count(PDF_PAGE_MARKER) == 3


def test_other_kind_does_not_touch_the_stream():
    consumed = False

    def chunks() -> Iterator[bytes]:
        nonlocal consumed
        consumed = True
        yield b"payload"

    stats = compute_content_stats(chunks(), ContentKind.OTHER)

    assert stats == ContentStats()
    assert consumed is False, "для прочих типов файл не должен открываться"


@pytest.mark.parametrize(
    ("mime", "expected"),
    [
        ("text/plain", ContentKind.TEXT),
        ("text/markdown", ContentKind.TEXT),
        ("application/pdf", ContentKind.PDF),
        ("application/octet-stream", ContentKind.OTHER),
        ("image/png", ContentKind.OTHER),
    ],
)
def test_detect_content_kind(mime: str, expected: ContentKind):
    assert detect_content_kind(mime) is expected


def test_metadata_for_text_includes_content_metrics():
    facts = FileFacts(original_name="a.txt", mime_type="text/plain", size=6)

    metadata = build_metadata(facts, ContentStats(line_count=3, char_count=6))

    assert metadata == {
        "extension": ".txt",
        "size_bytes": 6,
        "mime_type": "text/plain",
        "line_count": 3,
        "char_count": 6,
    }


def test_metadata_for_pdf_never_reports_zero_pages():
    facts = FileFacts(original_name="a.pdf", mime_type="application/pdf", size=10)

    metadata = build_metadata(facts, ContentStats(pdf_page_count=0))

    assert metadata["approx_page_count"] == 1


def test_metadata_for_other_types_has_no_content_metrics():
    facts = FileFacts(original_name="a.bin", mime_type="application/octet-stream", size=10)

    metadata = build_metadata(facts, ContentStats())

    assert metadata == {
        "extension": ".bin",
        "size_bytes": 10,
        "mime_type": "application/octet-stream",
    }
