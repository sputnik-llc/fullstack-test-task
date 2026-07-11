from sqlalchemy import select

from src.models import Alert


async def _upload(client, title, filename, content, mime="text/plain"):
    return await client.post(
        "/files",
        data={"title": title},
        files={"file": (filename, content, mime)},
    )


async def test_create_returns_201_and_hides_stored_name(client):
    response = await _upload(client, "Doc", "note.txt", b"hello world")

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Doc"
    assert body["original_name"] == "note.txt"
    assert body["processing_status"] == "uploaded"
    assert "stored_name" not in body


async def test_empty_file_rejected(client):
    response = await _upload(client, "Empty", "empty.txt", b"")

    assert response.status_code == 400
    assert response.json()["detail"] == "File is empty"


async def test_get_missing_returns_404(client):
    response = await client.get("/files/does-not-exist")

    assert response.status_code == 404
    assert response.json()["detail"] == "File not found"


async def test_list_endpoints(client):
    files = await client.get("/files")
    alerts = await client.get("/alerts")

    assert files.status_code == 200 and isinstance(files.json(), list)
    assert alerts.status_code == 200 and isinstance(alerts.json(), list)


async def test_update_title(client):
    created = await _upload(client, "Old", "n.txt", b"x")
    file_id = created.json()["id"]

    response = await client.patch(f"/files/{file_id}", json={"title": "New"})

    assert response.status_code == 200
    assert response.json()["title"] == "New"


async def test_delete_cascades_alerts(client, session):
    created = await _upload(client, "D", "n.txt", b"hello")
    file_id = created.json()["id"]
    session.add(Alert(file_id=file_id, level="info", message="x"))
    await session.commit()

    response = await client.delete(f"/files/{file_id}")
    assert response.status_code == 204

    assert (await client.get(f"/files/{file_id}")).status_code == 404
    remaining = await session.execute(select(Alert).where(Alert.file_id == file_id))
    assert list(remaining.scalars().all()) == []


async def test_download_returns_content(client):
    created = await _upload(client, "Dl", "n.txt", b"content-here")
    file_id = created.json()["id"]

    response = await client.get(f"/files/{file_id}/download")

    assert response.status_code == 200
    assert response.content == b"content-here"
