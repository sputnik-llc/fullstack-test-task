from src.scan.rules import evaluate_scan


def test_clean_text_file():
    result = evaluate_scan(
        original_name="note.txt",
        mime_type="text/plain",
        size=100,
    )
    assert result.scan_status == "clean"
    assert result.requires_attention is False


def test_suspicious_extension():
    result = evaluate_scan(
        original_name="payload.js",
        mime_type="application/javascript",
        size=10,
    )
    assert result.scan_status == "suspicious"
    assert "suspicious extension .js" in result.scan_details


def test_large_file():
    result = evaluate_scan(
        original_name="big.bin",
        mime_type="application/octet-stream",
        size=11 * 1024 * 1024,
    )
    assert result.scan_status == "suspicious"
    assert "10 MB" in result.scan_details


def test_pdf_mime_mismatch():
    result = evaluate_scan(
        original_name="doc.pdf",
        mime_type="text/plain",
        size=10,
    )
    assert result.scan_status == "suspicious"
    assert "pdf extension" in result.scan_details
