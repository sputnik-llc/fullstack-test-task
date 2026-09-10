import pytest

from src.domain.alert_rules import build_alert
from src.domain.enums import AlertLevel, ProcessingStatus


def test_processed_clean_file_gives_info():
    draft = build_alert(ProcessingStatus.PROCESSED, requires_attention=False, scan_details="no threats found")

    assert draft.level is AlertLevel.INFO
    assert draft.message == "File processed successfully"


def test_suspicious_file_gives_warning_with_details():
    draft = build_alert(
        ProcessingStatus.PROCESSED,
        requires_attention=True,
        scan_details="suspicious extension .sh",
    )

    assert draft.level is AlertLevel.WARNING
    assert draft.message == "File requires attention: suspicious extension .sh"


def test_failed_processing_gives_critical():
    draft = build_alert(ProcessingStatus.FAILED, requires_attention=False, scan_details=None)

    assert draft.level is AlertLevel.CRITICAL
    assert draft.message == "File processing failed"


@pytest.mark.parametrize("requires_attention", [True, False])
def test_failed_wins_over_requires_attention(requires_attention: bool):
    # Порядок веток важен: подозрительный файл, у которого потерялся блоб,
    # должен дать critical, а не warning.
    draft = build_alert(ProcessingStatus.FAILED, requires_attention=requires_attention, scan_details="whatever")

    assert draft.level is AlertLevel.CRITICAL
