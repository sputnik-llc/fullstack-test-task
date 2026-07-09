from datetime import UTC, datetime
from types import SimpleNamespace

from fastapi.testclient import TestClient

from src.app import app


def make_file_item(**overrides):
    values = {
        "id": "file-1",
        "title": "Report",
        "original_name": "report.txt",
        "stored_name": "file-1.txt",
        "mime_type": "text/plain",
        "size": 11,
        "processing_status": "uploaded",
        "scan_status": None,
        "scan_details": None,
        "metadata_json": None,
        "requires_attention": False,
        "created_at": datetime(2026, 1, 1, tzinfo=UTC),
        "updated_at": datetime(2026, 1, 1, tzinfo=UTC),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_list_files_endpoint(monkeypatch):
    async def fake_list_files():
        return [make_file_item()]

    monkeypatch.setattr("src.app.list_files", fake_list_files)

    response = TestClient(app).get("/files")

    assert response.status_code == 200
    assert response.json()[0]["id"] == "file-1"
    assert response.json()[0]["title"] == "Report"


def test_create_file_endpoint_queues_scan(monkeypatch):
    queued_ids: list[str] = []

    async def fake_create_file(title, upload_file):
        assert title == "Report"
        assert upload_file.filename == "report.txt"
        return make_file_item(title=title, original_name=upload_file.filename)

    monkeypatch.setattr("src.app.create_file", fake_create_file)
    monkeypatch.setattr(
        "src.app.scan_file_for_threats",
        SimpleNamespace(delay=lambda file_id: queued_ids.append(file_id)),
    )

    response = TestClient(app).post(
        "/files",
        data={"title": "Report"},
        files={"file": ("report.txt", b"hello world", "text/plain")},
    )

    assert response.status_code == 201
    assert response.json()["id"] == "file-1"
    assert queued_ids == ["file-1"]
