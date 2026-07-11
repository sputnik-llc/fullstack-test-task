"""Unit tests for scan heuristics — boundaries and combinations."""

import pytest

from src.scan.rules import SIZE_THRESHOLD_BYTES, evaluate_scan


@pytest.mark.parametrize(
    "name,mime,size",
    [
        ("note.txt", "text/plain", 1),
        ("note.txt", "text/plain", SIZE_THRESHOLD_BYTES),
        ("doc.pdf", "application/pdf", 100),
        ("doc.pdf", "application/octet-stream", 100),
        ("image.PNG", "image/png", 500),
        ("noext", "application/octet-stream", 10),
    ],
)
def test_clean_cases(name: str, mime: str, size: int) -> None:
    result = evaluate_scan(original_name=name, mime_type=mime, size=size)
    assert result.scan_status == "clean"
    assert result.requires_attention is False
    assert result.scan_details == "no threats found"


@pytest.mark.parametrize("ext", [".exe", ".bat", ".cmd", ".sh", ".js", ".JS", ".Exe"])
def test_suspicious_extensions(ext: str) -> None:
    # Path.suffix.lower() normalizes case for extension check via .lower() on suffix
    name = f"payload{ext}"
    result = evaluate_scan(original_name=name, mime_type="application/octet-stream", size=10)
    # evaluate_scan uses Path.suffix.lower()
    assert result.scan_status == "suspicious"
    assert result.requires_attention is True
    assert "suspicious extension" in result.scan_details


def test_size_boundary_equal_is_clean() -> None:
    result = evaluate_scan(
        original_name="big.bin",
        mime_type="application/octet-stream",
        size=SIZE_THRESHOLD_BYTES,
    )
    assert result.scan_status == "clean"


def test_size_boundary_plus_one_is_suspicious() -> None:
    result = evaluate_scan(
        original_name="big.bin",
        mime_type="application/octet-stream",
        size=SIZE_THRESHOLD_BYTES + 1,
    )
    assert result.scan_status == "suspicious"
    assert "larger than 10 MB" in result.scan_details


def test_custom_size_threshold() -> None:
    result = evaluate_scan(
        original_name="x.bin",
        mime_type="application/octet-stream",
        size=101,
        size_threshold_bytes=100,
    )
    assert result.scan_status == "suspicious"


def test_pdf_mime_mismatch() -> None:
    result = evaluate_scan(original_name="doc.pdf", mime_type="text/plain", size=10)
    assert result.scan_status == "suspicious"
    assert "pdf extension does not match mime type" in result.scan_details


def test_combined_reasons() -> None:
    result = evaluate_scan(
        original_name="payload.js",
        mime_type="application/javascript",
        size=SIZE_THRESHOLD_BYTES + 5,
    )
    assert result.scan_status == "suspicious"
    assert "suspicious extension .js" in result.scan_details
    assert "larger than 10 MB" in result.scan_details
    assert ", " in result.scan_details


def test_pdf_and_large_combined() -> None:
    result = evaluate_scan(
        original_name="huge.pdf",
        mime_type="text/html",
        size=SIZE_THRESHOLD_BYTES + 1,
    )
    assert result.requires_attention is True
    assert "larger than 10 MB" in result.scan_details
    assert "pdf extension" in result.scan_details
