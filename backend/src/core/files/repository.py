from typing import final

from core.common.repository import BaseRepository
from core.files.models import StoredFile


@final
class FilesRepository(BaseRepository[StoredFile, str]):
    model = StoredFile
