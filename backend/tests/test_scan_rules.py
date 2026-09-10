from pathlib import Path

import pytest

from src.core.config import settings
from src.domain.enums import ScanStatus
from src.domain.scan_rules import FileFacts, scan


def facts(name: str = "report.txt", mime: str = "text/plain", size: int = 100) -> FileFacts:
    return FileFacts(original_name=name, mime_type=mime, size=size)


def test_clean_file():
    result = scan(facts())

    assert result.status is ScanStatus.CLEAN
    assert result.details == "no threats found"
    assert result.requires_attention is False


@pytest.mark.parametrize("name", ["a.exe", "a.bat", "a.cmd", "a.sh", "a.js"])
def test_suspicious_extensions(name: str):
    result = scan(facts(name=name))

    assert result.status is ScanStatus.SUSPICIOUS
    assert result.details == f"suspicious extension {Path(name).suffix}"
    assert result.requires_attention is True


def test_extension_check_is_case_insensitive():
    assert scan(facts(name="VIRUS.EXE")).status is ScanStatus.SUSPICIOUS


def test_file_without_extension_is_clean():
    assert scan(facts(name="README")).status is ScanStatus.CLEAN


@pytest.mark.parametrize(
    ("size", "expected"),
    [
        (10 * 1024 * 1024, ScanStatus.CLEAN),  # ровно порог - ещё чистый
        (10 * 1024 * 1024 + 1, ScanStatus.SUSPICIOUS),  # сравнение строгое
    ],
)
def test_size_threshold_is_strict(size: int, expected: ScanStatus):
    assert scan(facts(size=size)).status is expected


def test_size_threshold_comes_from_settings(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "large_file_threshold", 2 * 1024 * 1024)
    result = scan(facts(size=3 * 1024 * 1024))

    assert result.status is ScanStatus.SUSPICIOUS
    # Текст сообщения считается от порога, а не захардкожен.
    assert result.details == "file is larger than 2 MB"


@pytest.mark.parametrize(
    ("mime", "expected"),
    [
        ("application/pdf", ScanStatus.CLEAN),
        ("application/octet-stream", ScanStatus.CLEAN),  # осознанное послабление
        ("text/plain", ScanStatus.SUSPICIOUS),
    ],
)
def test_pdf_mime_mismatch(mime: str, expected: ScanStatus):
    assert scan(facts(name="doc.pdf", mime=mime)).status is expected


def test_reasons_are_joined_in_fixed_order():
    # scan_details попадает в БД и в текст алерта: порядок - часть контракта
    result = scan(facts(name="big.js", size=20 * 1024 * 1024))

    assert result.details == "suspicious extension .js, file is larger than 10 MB"
