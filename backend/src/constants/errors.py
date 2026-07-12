import enum

from pydantic import BaseModel


class Error(BaseModel):
    detail: str


class ErrorCodes(enum.Enum):
    ERROR_SAVE_FILE = "Error save file"
    FILE_IS_EMPTY = "File is empty"
    FILE_NOT_FOUND = "File not found"
    ERROR_REMOVE_FILE = "Error remove file"
    ERROR_SEND_MAIL = "Error send mail"


class DomainError(Exception):
    code: ErrorCodes

    def __init__(self, code: ErrorCodes, message: str | None = None):
        self.code = code
        super().__init__(message)


ERROR_STATUS_MAP = {
    ErrorCodes.ERROR_SAVE_FILE: 400,
    ErrorCodes.FILE_IS_EMPTY: 400,
    ErrorCodes.FILE_NOT_FOUND: 404,
    ErrorCodes.ERROR_REMOVE_FILE: 400,
}
