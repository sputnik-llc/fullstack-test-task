"""Shared request validators."""

from uuid import UUID

from fastapi import HTTPException, Path
from starlette import status


def file_id_path(file_id: str = Path(..., min_length=36, max_length=36)) -> str:
    """Validate path file_id as UUID string."""
    try:
        return str(UUID(file_id))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid file_id format",
        ) from exc
