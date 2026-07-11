from enum import StrEnum


class FileExtention(StrEnum):
    exe = ".exe"
    bat = ".bat"
    cmd = ".cmd"
    sh = ".sh"
    js = ".js"
    pdf = ".pdf"


class MimeType(StrEnum):
    pdf = "application/pdf"
    octet_stream = "application/octet-stream"


class ScanStatus(StrEnum):
    suspicious = "suspicious"
    clean = "clean"
    failed = "failed"


class ProcessingStatus(StrEnum):
    uploaded = "uploaded"
    processing = "processing"
    failed = "failed"
    processed = "processed"


class AlertLevel(StrEnum):
    critical = "critical"
    warning = "warning"
    info = "info"
