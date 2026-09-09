import base64
import binascii
from uuid import UUID

from fastapi import HTTPException, status
from pydantic import AwareDatetime, BaseModel, ValidationError

from app.domain.pagination import FileCursor


class CursorPayload(BaseModel):
    created_at: AwareDatetime
    id: UUID


def decode_file_cursor(value: str | None) -> FileCursor | None:
    if value is None:
        return None
    try:
        raw = base64.b64decode(value, altchars=b"-_", validate=True)
        payload = CursorPayload.model_validate_json(raw)
    except (ValueError, binascii.Error, ValidationError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Invalid file cursor"
        ) from error
    return FileCursor(created_at=payload.created_at, id=str(payload.id))


def encode_file_cursor(cursor: FileCursor | None) -> str | None:
    if cursor is None:
        return None
    payload = CursorPayload(created_at=cursor.created_at, id=UUID(cursor.id))
    return base64.urlsafe_b64encode(payload.model_dump_json().encode()).decode()
