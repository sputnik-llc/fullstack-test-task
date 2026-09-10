from pathlib import Path

from httpx import AsyncClient

TEXT = b"a\nb\nc\n"


async def upload(client: AsyncClient, title: str = "Договор", name: str = "doc.txt", body: bytes = TEXT):
    return await client.post(
        "/files",
        data={"title": title},
        files={"file": (name, body, "text/plain")},
    )


async def test_upload_returns_created_file(client: AsyncClient):
    response = await upload(client)

    assert response.status_code == 201
    payload = response.json()
    assert payload["title"] == "Договор"
    assert payload["original_name"] == "doc.txt"
    assert payload["size"] == len(TEXT)
    assert payload["mime_type"] == "text/plain"
    # Обработка ещё не начиналась - оба статуса стартовые.
    assert payload["processing_status"] == "uploaded"
    assert payload["scan_status"] == "pending"
    assert payload["metadata_json"] is None


async def test_upload_writes_blob_to_storage(client: AsyncClient, storage_dir: Path):
    file_id = (await upload(client)).json()["id"]

    # stored_name наружу не отдаётся, поэтому ищем блоб по префиксу с id.
    stored = list(storage_dir.glob(f"{file_id}*"))
    assert len(stored) == 1
    assert stored[0].read_bytes() == TEXT


async def test_upload_schedules_processing(client: AsyncClient, dispatched: list[str]):
    file_id = (await upload(client)).json()["id"]

    assert dispatched == [file_id]


async def test_upload_rejects_empty_file(client: AsyncClient, dispatched: list[str], storage_dir: Path):
    response = await upload(client, body=b"")

    assert response.status_code == 400
    assert response.json() == {"detail": "File is empty"}
    assert dispatched == [], "обработку пустого файла ставить в очередь незачем"
    assert list(storage_dir.glob("*")) == [], "блоб не должен остаться на диске"


async def test_list_returns_newest_first(client: AsyncClient):
    first = (await upload(client, title="Первый")).json()["id"]
    second = (await upload(client, title="Второй")).json()["id"]

    response = await client.get("/files")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [second, first]


async def test_get_unknown_file_returns_404(client: AsyncClient):
    response = await client.get("/files/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {"detail": "File not found"}


async def test_rename_file(client: AsyncClient):
    file_id = (await upload(client)).json()["id"]

    response = await client.patch(f"/files/{file_id}", json={"title": "Новое название"})

    assert response.status_code == 200
    assert response.json()["title"] == "Новое название"
    assert (await client.get(f"/files/{file_id}")).json()["title"] == "Новое название"


async def test_rename_unknown_file_returns_404(client: AsyncClient):
    response = await client.patch("/files/does-not-exist", json={"title": "x"})

    assert response.status_code == 404


async def test_download_returns_file_content(client: AsyncClient):
    file_id = (await upload(client)).json()["id"]

    response = await client.get(f"/files/{file_id}/download")

    assert response.status_code == 200
    assert response.content == TEXT


async def test_download_returns_404_when_blob_is_missing(client: AsyncClient, storage_dir: Path):
    file_id = (await upload(client)).json()["id"]
    blobs = list(storage_dir.glob(f"{file_id}*"))
    assert len(blobs) == 1
    blobs[0].unlink()

    response = await client.get(f"/files/{file_id}/download")

    assert response.status_code == 404
    assert response.json() == {"detail": "Stored file not found"}


async def test_delete_removes_file_and_blob(client: AsyncClient, storage_dir: Path):
    file_id = (await upload(client)).json()["id"]

    response = await client.delete(f"/files/{file_id}")

    assert response.status_code == 204
    assert (await client.get(f"/files/{file_id}")).status_code == 404
    assert list(storage_dir.glob(f"{file_id}*")) == []


async def test_delete_unknown_file_returns_404(client: AsyncClient):
    assert (await client.delete("/files/does-not-exist")).status_code == 404
