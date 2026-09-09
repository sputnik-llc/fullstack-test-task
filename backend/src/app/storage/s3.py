from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from aiobotocore.response import StreamingBody
from botocore.exceptions import ClientError

if TYPE_CHECKING:
    from types_aiobotocore_s3 import S3Client


@dataclass
class FileStream:
    body: StreamingBody
    size: int


class S3FileStorage:
    def __init__(self, client: S3Client, bucket: str) -> None:
        self.client = client
        self.bucket = bucket

    async def ensure_bucket(self) -> None:
        try:
            await self.client.head_bucket(Bucket=self.bucket)
        except ClientError as error:
            if error.response.get("ResponseMetadata", {}).get("HTTPStatusCode") != 404:
                raise
            try:
                await self.client.create_bucket(Bucket=self.bucket)
            except self.client.exceptions.BucketAlreadyOwnedByYou:
                pass

    async def exists(self, key: str) -> bool:
        try:
            await self.client.head_object(Bucket=self.bucket, Key=key)
        except ClientError as error:
            if error.response.get("ResponseMetadata", {}).get("HTTPStatusCode") == 404:
                return False
            raise
        return True

    async def open_file(self, filename: str) -> FileStream:
        try:
            response = await self.client.get_object(Bucket=self.bucket, Key=filename)
        except self.client.exceptions.NoSuchKey as error:
            raise FileNotFoundError(filename) from error
        return FileStream(body=response["Body"], size=response["ContentLength"])

    async def read_file(self, filename: str) -> bytes:
        stream = await self.open_file(filename)
        async with stream.body:
            return await stream.body.read()

    async def save_file(self, filename: str, content: bytes) -> None:
        await self.client.put_object(Bucket=self.bucket, Key=filename, Body=content)

    async def delete(self, key: str) -> None:
        await self.client.delete_object(Bucket=self.bucket, Key=key)
