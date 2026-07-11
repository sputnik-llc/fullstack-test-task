from src.services.scan_rules import evaluate_scan


def test_clean_file():
    assert evaluate_scan("note.txt", 100, "text/plain") == (
        "clean",
        "no threats found",
        False,
    )


def test_suspicious_extension():
    assert evaluate_scan("virus.exe", 10, "application/octet-stream") == (
        "suspicious",
        "suspicious extension .exe",
        True,
    )


def test_large_file():
    status, details, attention = evaluate_scan(
        "big.bin", 10 * 1024 * 1024 + 1, "application/octet-stream"
    )
    assert status == "suspicious"
    assert details == "file is larger than 10 MB"
    assert attention is True


def test_pdf_mime_mismatch():
    status, details, _ = evaluate_scan("fake.pdf", 10, "text/plain")
    assert status == "suspicious"
    assert details == "pdf extension does not match mime type"


def test_pdf_matching_mime_is_clean():
    assert evaluate_scan("doc.pdf", 10, "application/pdf")[0] == "clean"


def test_multiple_reasons_joined():
    status, details, _ = evaluate_scan(
        "script.exe", 10 * 1024 * 1024 + 1, "application/octet-stream"
    )
    assert status == "suspicious"
    assert details == "suspicious extension .exe, file is larger than 10 MB"
