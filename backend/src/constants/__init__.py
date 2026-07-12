import enum


class AlertLevel(enum.StrEnum):
    INFO = "Info"
    WARNING = "Warning"
    CRITICAL = "Critical"


class FileProcessingStatus(enum.StrEnum):
    UPLOADED = "Uploaded"
    PROCESSED = "Processed"


class ScanStatus(enum.StrEnum):
    SUCCESS = "Success"
    FAILED = "Failed"
