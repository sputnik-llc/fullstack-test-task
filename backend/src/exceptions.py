class DomainError(Exception):
    """Base class for domain-level errors (transport-agnostic)."""


class FileNotFound(DomainError):
    pass


class EmptyFile(DomainError):
    pass


class StoredFileMissing(DomainError):
    pass
