class AppError(Exception):
    """Базовая доменная ошибка."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class ResourceNotFoundError(AppError):
    """Ресурс не найден."""


class EmptyUploadError(AppError):
    """Загружен пустой файл."""


class PayloadTooLargeError(AppError):
    """Превышен лимит размера upload."""


class StorageIOError(AppError):
    """Ошибка файлового хранилища."""


class ValidationDomainError(AppError):
    """Доменная ошибка валидации входных данных."""
