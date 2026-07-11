"""API tests: system + files + alerts endpoints, validation, errors."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.data import alerts as alerts_data
from src.data import files as files_data
from src.use_cases.pipeline import run_file_pipeline
from tests.conftest import unique_title, upload_file


@pytest.mark.asyncio
async def test_health(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_list_files_empty(client: AsyncClient) -> None:
    response = await client.get("/files")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_list_alerts_empty(client: AsyncClient) -> None:
    response = await client.get("/alerts")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_upload_success_shape_and_no_stored_name(
    client: AsyncClient, enqueue_calls: list[str], settings
) -> None:
    title = unique_title("ok")
    response = await upload_file(
        client,
        title=title,
        filename="note.txt",
        content=b"hello\nworld\n",
        content_type="text/plain",
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["title"] == title
    assert body["original_name"] == "note.txt"
    assert body["mime_type"] == "text/plain"
    assert body["size"] == 12
    assert body["processing_status"] == "uploaded"
    assert body["scan_status"] is None
    assert body["requires_attention"] is False
    assert "stored_name" not in body
    assert body["id"] in enqueue_calls
    # object exists on disk
    files = list(Path(settings.storage_dir).iterdir())
    assert len(files) == 1


@pytest.mark.asyncio
async def test_upload_empty_file_400(client: AsyncClient) -> None:
    response = await upload_file(client, title="empty", filename="e.bin", content=b"")
    assert response.status_code == 400
    assert response.json()["detail"] == "File is empty"


@pytest.mark.asyncio
async def test_upload_oversize_413(client: AsyncClient, settings) -> None:
    content = b"x" * (settings.max_upload_bytes + 1)
    response = await upload_file(client, title="big", filename="big.bin", content=content)
    assert response.status_code == 413
    assert "max size" in response.json()["detail"]
    assert list(Path(settings.storage_dir).iterdir()) == []


@pytest.mark.asyncio
async def test_upload_missing_title_422(client: AsyncClient) -> None:
    response = await client.post(
        "/files",
        files={"file": ("a.txt", b"data", "text/plain")},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_upload_missing_file_422(client: AsyncClient) -> None:
    response = await client.post("/files", data={"title": "no-file"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_upload_title_whitespace_only_422(client: AsyncClient) -> None:
    response = await upload_file(client, title="   ", filename="a.txt", content=b"x")
    assert response.status_code == 422
    assert response.json()["detail"] == "title must not be empty"


@pytest.mark.asyncio
async def test_upload_title_max_length_boundary(client: AsyncClient) -> None:
    ok = "a" * 255
    response = await upload_file(client, title=ok, content=b"x")
    assert response.status_code == 201
    assert response.json()["title"] == ok

    too_long = "a" * 256
    response2 = await upload_file(client, title=too_long, content=b"x")
    assert response2.status_code == 422


@pytest.mark.asyncio
async def test_upload_strips_title(client: AsyncClient) -> None:
    response = await upload_file(client, title="  padded  ", content=b"x")
    assert response.status_code == 201
    assert response.json()["title"] == "padded"


@pytest.mark.asyncio
async def test_upload_enqueue_failure_keeps_row(
    client: AsyncClient, app, enqueue_fail, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("src.api.routes_files.enqueue_file_pipeline", enqueue_fail)
    response = await upload_file(client, title="kept", content=b"payload")
    assert response.status_code == 201
    file_id = response.json()["id"]
    got = await client.get(f"/files/{file_id}")
    assert got.status_code == 200
    assert got.json()["processing_status"] == "uploaded"


@pytest.mark.asyncio
async def test_get_file_ok_and_404_and_invalid_id(client: AsyncClient) -> None:
    created = await upload_file(client, title="g", content=b"x")
    file_id = created.json()["id"]

    ok = await client.get(f"/files/{file_id}")
    assert ok.status_code == 200
    assert ok.json()["id"] == file_id
    assert "stored_name" not in ok.json()

    missing = await client.get(f"/files/{uuid4()}")
    assert missing.status_code == 404
    assert missing.json()["detail"] == "File not found"

    # wrong length → FastAPI Path min/max_length 422 (list detail)
    bad = await client.get("/files/not-a-uuid")
    assert bad.status_code == 422
    assert isinstance(bad.json()["detail"], list)

    short = await client.get("/files/123")
    assert short.status_code == 422

    # length 36 but not a UUID → custom domain-style message from file_id_path
    invalid_uuid = "z" * 36
    invalid = await client.get(f"/files/{invalid_uuid}")
    assert invalid.status_code == 422
    assert invalid.json()["detail"] == "Invalid file_id format"


@pytest.mark.asyncio
async def test_patch_title_ok_and_validation(client: AsyncClient) -> None:
    created = await upload_file(client, title="old", content=b"x")
    file_id = created.json()["id"]

    ok = await client.patch(f"/files/{file_id}", json={"title": "  new title  "})
    assert ok.status_code == 200
    assert ok.json()["title"] == "new title"

    empty = await client.patch(f"/files/{file_id}", json={"title": "   "})
    assert empty.status_code == 422
    # Pydantic field_validator → RequestValidationError list detail
    assert isinstance(empty.json()["detail"], list)

    missing_body = await client.patch(f"/files/{file_id}", json={})
    assert missing_body.status_code == 422

    not_found = await client.patch(f"/files/{uuid4()}", json={"title": "x"})
    assert not_found.status_code == 404


@pytest.mark.asyncio
async def test_download_ok_and_missing(client: AsyncClient, settings) -> None:
    created = await upload_file(
        client,
        title="dl",
        filename="report.txt",
        content=b"download-me",
        content_type="text/plain",
    )
    file_id = created.json()["id"]

    response = await client.get(f"/files/{file_id}/download")
    assert response.status_code == 200
    assert response.content == b"download-me"
    assert "report.txt" in response.headers.get("content-disposition", "")

    # remove disk object → 404 Stored file not found
    for path in Path(settings.storage_dir).iterdir():
        path.unlink()
    missing_disk = await client.get(f"/files/{file_id}/download")
    assert missing_disk.status_code == 404
    assert missing_disk.json()["detail"] == "Stored file not found"

    missing_row = await client.get(f"/files/{uuid4()}/download")
    assert missing_row.status_code == 404


@pytest.mark.asyncio
async def test_delete_and_cascade_alerts(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
    settings,
) -> None:
    created = await upload_file(client, title="to-del", filename="a.txt", content=b"z")
    file_id = created.json()["id"]

    # run pipeline to create alert
    async with db_session_factory() as session:
        await run_file_pipeline(session=session, file_id=file_id)

    alerts_before = await client.get("/alerts")
    assert any(a["file_id"] == file_id for a in alerts_before.json())

    deleted = await client.delete(f"/files/{file_id}")
    assert deleted.status_code == 204
    assert deleted.content == b""

    assert (await client.get(f"/files/{file_id}")).status_code == 404
    alerts_after = await client.get("/alerts")
    assert all(a["file_id"] != file_id for a in alerts_after.json())

    # disk cleaned
    assert list(Path(settings.storage_dir).glob(f"{file_id}*")) == []

    again = await client.delete(f"/files/{file_id}")
    assert again.status_code == 404


@pytest.mark.asyncio
async def test_list_files_order_and_alerts_after_pipeline(
    client: AsyncClient,
    db_session_factory: async_sessionmaker[AsyncSession],
) -> None:
    first = await upload_file(client, title="first", filename="a.txt", content=b"1")
    second = await upload_file(client, title="second", filename="b.js", content=b"2")
    id1, id2 = first.json()["id"], second.json()["id"]

    async with db_session_factory() as session:
        await run_file_pipeline(session=session, file_id=id1)
        await run_file_pipeline(session=session, file_id=id2)

    files = (await client.get("/files")).json()
    assert [f["id"] for f in files][:2] == [id2, id1]  # created_at desc

    f2 = next(f for f in files if f["id"] == id2)
    assert f2["scan_status"] == "suspicious"
    assert f2["processing_status"] == "processed"

    alerts = (await client.get("/alerts")).json()
    levels = {a["file_id"]: a["level"] for a in alerts}
    assert levels[id1] == "info"
    assert levels[id2] == "warning"
    for alert in alerts:
        assert set(alert.keys()) == {"id", "file_id", "level", "message", "created_at"}


@pytest.mark.asyncio
async def test_openapi_available(client: AsyncClient) -> None:
    response = await client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    assert "/files" in paths
    assert "/alerts" in paths
    assert "/health" in paths
