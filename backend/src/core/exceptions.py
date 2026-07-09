from __future__ import annotations


class DomainError(Exception):
    """Base class for expected, user-facing domain errors."""


class NotFoundError(DomainError):
    """A referenced entity does not exist."""


class EmptyFileError(DomainError):
    """The uploaded file had no content."""


class FileTooLargeError(DomainError):
    """The uploaded file exceeded the configured size limit."""

    def __init__(self, limit: int) -> None:
        super().__init__(f"File exceeds the maximum allowed size of {limit} bytes")
        self.limit = limit


class StoredFileMissingError(DomainError):
    """The DB row exists but the underlying file on disk is gone."""
