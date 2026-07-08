from __future__ import annotations

from sqlalchemy import select

from src.db.models import Alert, StoredFile


async def test_full_lifecycle(client, enqueued) -> None:
    resp = await client.post(
        "/files",
        data={"title": "My note"},
        files={"file": ("note.txt", b"hello world", "text/plain")},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["title"] == "My note"
    assert body["processing_status"] == "uploaded"
    assert body["size"] == 11
    file_id = body["id"]
    assert enqueued.calls == [file_id]

    resp = await client.get("/files")
    assert resp.status_code == 200
    assert len(resp.json()) == 1

    resp = await client.get(f"/files/{file_id}")
    assert resp.status_code == 200
    assert resp.json()["original_name"] == "note.txt"

    resp = await client.patch(f"/files/{file_id}", json={"title": "Renamed"})
    assert resp.status_code == 200
    assert resp.json()["title"] == "Renamed"

    resp = await client.get(f"/files/{file_id}/download")
    assert resp.status_code == 200
    assert resp.content == b"hello world"

    resp = await client.delete(f"/files/{file_id}")
    assert resp.status_code == 204

    resp = await client.get(f"/files/{file_id}")
    assert resp.status_code == 404


async def test_empty_file_rejected(client) -> None:
    resp = await client.post(
        "/files",
        data={"title": "empty"},
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert resp.status_code == 400


async def test_get_unknown_returns_404(client) -> None:
    resp = await client.get("/files/unknown")
    assert resp.status_code == 404


async def test_download_missing_on_disk_returns_404(client, storage) -> None:
    resp = await client.post(
        "/files",
        data={"title": "gone"},
        files={"file": ("gone.txt", b"data", "text/plain")},
    )
    file_id = resp.json()["id"]

    # Simulate storage drift: the row exists but the file was removed.
    for path in storage.base_dir.iterdir():
        path.unlink()

    resp = await client.get(f"/files/{file_id}/download")
    assert resp.status_code == 404


async def test_delete_cascades_alerts(client, session_maker) -> None:
    """A file that has been scanned owns alert rows; deleting it must not 500
    (the FK is ON DELETE CASCADE)."""
    resp = await client.post(
        "/files",
        data={"title": "scanned"},
        files={"file": ("note.txt", b"data", "text/plain")},
    )
    file_id = resp.json()["id"]

    async with session_maker() as s:
        s.add(Alert(file_id=file_id, level="info", message="scanned ok"))
        await s.commit()

    resp = await client.delete(f"/files/{file_id}")
    assert resp.status_code == 204

    async with session_maker() as s:
        assert await s.get(StoredFile, file_id) is None
        remaining = (await s.execute(select(Alert).where(Alert.file_id == file_id))).scalars().all()
        assert remaining == []
