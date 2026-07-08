from __future__ import annotations

from pathlib import Path

from src.services.scan_rules import detect_threats, extract_metadata, summarize

THRESHOLD = 10 * 1024 * 1024


def test_clean_small_file() -> None:
    assert (
        detect_threats(extension=".txt", size=100, mime_type="text/plain", size_threshold=THRESHOLD)
        == []
    )


def test_suspicious_extension() -> None:
    reasons = detect_threats(
        extension=".exe", size=100, mime_type="application/octet-stream", size_threshold=THRESHOLD
    )
    assert reasons == ["suspicious extension .exe"]


def test_oversize_flagged() -> None:
    reasons = detect_threats(
        extension=".txt", size=THRESHOLD + 1, mime_type="text/plain", size_threshold=THRESHOLD
    )
    assert reasons == ["file is larger than 10 MB"]


def test_pdf_mime_mismatch() -> None:
    reasons = detect_threats(
        extension=".pdf", size=100, mime_type="image/png", size_threshold=THRESHOLD
    )
    assert reasons == ["pdf extension does not match mime type"]


def test_pdf_octet_stream_allowed() -> None:
    # The generic octet-stream fallback is not treated as a mismatch.
    assert (
        detect_threats(
            extension=".pdf",
            size=100,
            mime_type="application/octet-stream",
            size_threshold=THRESHOLD,
        )
        == []
    )


def test_summarize_clean() -> None:
    assert summarize([]) == ("clean", "no threats found", False)


def test_summarize_suspicious() -> None:
    status, details, attention = summarize(["a", "b"])
    assert status == "suspicious"
    assert details == "a, b"
    assert attention is True


def test_extract_text_metadata(tmp_path: Path) -> None:
    path = tmp_path / "f.txt"
    path.write_bytes(b"line1\nline2\nline3")
    meta = extract_metadata(
        stored_path=path,
        mime_type="text/plain",
        size=18,
        extension=".txt",
        read_limit=5 * 1024 * 1024,
    )
    assert meta["line_count"] == 3
    assert meta["char_count"] == 17
    assert meta["extension"] == ".txt"


def test_extract_text_trailing_line_without_newline(tmp_path: Path) -> None:
    path = tmp_path / "f.txt"
    path.write_bytes(b"a\nb")  # two lines, no trailing newline
    meta = extract_metadata(
        stored_path=path,
        mime_type="text/plain",
        size=3,
        extension=".txt",
        read_limit=5 * 1024 * 1024,
    )
    assert meta["line_count"] == 2


def test_extract_pdf_metadata(tmp_path: Path) -> None:
    path = tmp_path / "f.pdf"
    path.write_bytes(b"header /Type /Page /Type /Page trailer")
    meta = extract_metadata(
        stored_path=path,
        mime_type="application/pdf",
        size=100,
        extension=".pdf",
        read_limit=5 * 1024 * 1024,
    )
    assert meta["approx_page_count"] == 2
