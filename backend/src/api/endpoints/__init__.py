from typing import Annotated

from fastapi import File
from fastapi import UploadFile

FileForm = Annotated[UploadFile, File()]
