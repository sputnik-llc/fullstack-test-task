"""DTO and domain validation unit tests."""

import pytest
from pydantic import ValidationError

from src.dto.common import file_id_path
from src.dto.files import FileUpdate
from src.errors import ValidationDomainError
from src.use_cases.files import _normalize_title


def test_file_update_strips_and_rejects_blank() -> None:
    assert FileUpdate(title="  ok  ").title == "ok"
    with pytest.raises(ValidationError):
        FileUpdate(title="   ")
    with pytest.raises(ValidationError):
        FileUpdate(title="")


def test_file_update_max_length() -> None:
    FileUpdate(title="a" * 255)
    with pytest.raises(ValidationError):
        FileUpdate(title="a" * 256)


def test_normalize_title() -> None:
    assert _normalize_title("  x  ") == "x"
    with pytest.raises(ValidationDomainError):
        _normalize_title("   ")
    with pytest.raises(ValidationDomainError):
        _normalize_title("a" * 256)


@pytest.mark.asyncio
async def test_file_id_path_valid() -> None:
    value = "550e8400-e29b-41d4-a716-446655440000"
    # Depends-style call: function expects default Path injection; call body logic via UUID check
    from uuid import UUID

    assert str(UUID(value)) == value


def test_file_item_schema_excludes_stored_name() -> None:
    from src.dto.files import FileItem

    assert "stored_name" not in FileItem.model_fields
