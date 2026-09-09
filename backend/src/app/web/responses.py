from urllib.parse import quote

from fastapi.responses import StreamingResponse
from starlette.types import Receive, Scope, Send

from app.storage.s3 import FileStream

DOWNLOAD_CHUNK_SIZE = 64 * 1024


class FileDownloadResponse(StreamingResponse):
    def __init__(self, stream: FileStream, filename: str, media_type: str) -> None:
        self.stream = stream
        super().__init__(
            stream.body.iter_chunks(chunk_size=DOWNLOAD_CHUNK_SIZE),
            media_type=media_type,
            headers={
                "Content-Length": str(stream.size),
                "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename, safe='')}",
            },
        )

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async with self.stream.body:
            await super().__call__(scope, receive, send)
