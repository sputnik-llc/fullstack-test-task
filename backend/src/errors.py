"""Domain exceptions — no HTTP coupling."""


class AppError(Exception):
    """Base domain error."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ResourceNotFoundError(AppError):
    pass


class EmptyUploadError(AppError):
    pass


class PayloadTooLargeError(AppError):
    pass


class StorageIOError(AppError):
    pass


class ValidationDomainError(AppError):
    pass
