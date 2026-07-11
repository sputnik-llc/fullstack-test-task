from src.data.columns import FILE_ITEM_COLUMNS
from src.dto.files import FileItem
from src.entities.stored_file import StoredFile


def test_file_item_projection_excludes_stored_name():
    names = {col.key for col in FILE_ITEM_COLUMNS}
    assert "stored_name" not in names
    schema_fields = set(FileItem.model_fields.keys())
    assert names == schema_fields
    assert "stored_name" in StoredFile.__table__.c
