async def upload_file(
    client,
    title: str,
    filename: str,
    content: bytes,
    mime_type: str = "text/plain",
):
    return await client.post(
        "/files",
        data={"title": title},
        files={"file": (filename, content, mime_type)},
    )

async def test_create_file_preserves_public_contract(client):
    response = await upload_file(client, "Report", "report.txt", b"hello")

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Report"
    assert body["original_name"] == "report.txt"
    assert body["processing_status"] == "uploaded"
    assert "stored_name" not in body

async def test_empty_file_returns_400(client):
    response = await upload_file(client, "Empty", "empty.txt", b"")

    assert response.status_code == 400
    assert response.json()["detail"] == "File is empty"

async def test_get_missing_file_returns_404(client):
    response = await client.get("/files/missing")

    assert response.status_code == 404
    assert response.json()["detail"] == "File not found"

async def test_update_file_title(client):
    created = await upload_file(client, "Old", "report.txt", b"content")

    response = await client.patch(
        f"/files/{created.json()['id']}",
        json={"title": "New"},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "New"

async def test_download_returns_uploaded_content(client):
    created = await upload_file(client, "Download", "report.txt", b"content-here")

    response = await client.get(f"/files/{created.json()['id']}/download")

    assert response.status_code == 200
    assert response.content == b"content-here"

async def test_delete_file_removes_it_from_api(client):
    created = await upload_file(client, "Delete", "report.txt", b"content")
    file_id = created.json()["id"]

    response = await client.delete(f"/files/{file_id}")

    assert response.status_code == 204
    assert (await client.get(f"/files/{file_id}")).status_code == 404

async def test_list_files_and_alerts(client):
    await upload_file(client, "Report", "report.txt", b"content")

    files_response = await client.get("/files")
    alerts_response = await client.get("/alerts")

    assert files_response.status_code == 200
    assert len(files_response.json()) == 1
    assert alerts_response.status_code == 200
    assert alerts_response.json() == []