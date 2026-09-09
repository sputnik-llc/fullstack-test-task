class AppError(Exception):
    detail = "Internal error"

    def __init__(self, detail: str | None = None) -> None:
        if detail is not None:
            self.detail = detail
        super().__init__(self.detail)


class FileNotFound(AppError):
    detail = "File not found"


class StoredBlobMissing(AppError):
    detail = "Stored file not found"


class EmptyFile(AppError):
    detail = "File is empty"


class FileTooLarge(AppError):
    detail = "File is too large"
