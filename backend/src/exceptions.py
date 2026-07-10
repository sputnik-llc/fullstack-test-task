class AppError(Exception):
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code


class NotFoundError(AppError):
    def __init__(self, message: str = "Not found"):
        super().__init__(message=message, status_code=404)


class ValidationError(AppError):
    def __init__(self, message: str = "Validation error"):
        super().__init__(message=message, status_code=400)
