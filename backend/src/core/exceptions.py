"""Domain-level exceptions.

Raised by the service/storage layers and mapped to HTTP responses at the API
boundary (see ``src/api/errors.py``). Keeping them domain-specific means the
business logic never imports FastAPI/HTTP concepts.
"""

from __future__ import annotations


class DomainError(Exception):
    """Base class for all expected, user-facing domain errors."""


class NotFoundError(DomainError):
    """A referenced entity (e.g. a file id) does not exist."""


class EmptyFileError(DomainError):
    """The uploaded file had no content."""


class FileTooLargeError(DomainError):
    """The uploaded file exceeded the configured size limit."""

    def __init__(self, limit: int) -> None:
        super().__init__(f"File exceeds the maximum allowed size of {limit} bytes")
        self.limit = limit


class StoredFileMissingError(DomainError):
    """The DB row exists but the underlying file on disk is gone."""
