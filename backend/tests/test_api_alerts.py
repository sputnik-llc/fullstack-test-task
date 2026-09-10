from httpx import AsyncClient
from sqlalchemy.orm import Session

from src.db.models import Alert
from tests.test_api_files import upload


def add_alert(session: Session, file_id: str, level: str = "info", message: str = "ok") -> None:
    session.add(Alert(file_id=file_id, level=level, message=message))
    session.commit()


async def test_alerts_are_listed_newest_first(client: AsyncClient, sync_session: Session):
    file_id = (await upload(client)).json()["id"]
    add_alert(sync_session, file_id, message="Первый")
    add_alert(sync_session, file_id, message="Второй")

    response = await client.get("/alerts")

    assert response.status_code == 200
    assert [item["message"] for item in response.json()] == ["Второй", "Первый"]


async def test_delete_file_removes_its_alerts(client: AsyncClient, sync_session: Session):
    """Регресс: DELETE падал 500 для любого обработанного файла.

    У каждого обработанного файла есть алерт, а внешний ключ был без
    ON DELETE CASCADE - удаление нарушало ограничение.
    """
    file_id = (await upload(client)).json()["id"]
    add_alert(sync_session, file_id, level="warning", message="File requires attention")

    assert len((await client.get("/alerts")).json()) == 1

    response = await client.delete(f"/files/{file_id}")

    assert response.status_code == 204
    assert (await client.get("/alerts")).json() == []


async def test_alerts_of_other_files_survive_deletion(client: AsyncClient, sync_session: Session):
    kept_id = (await upload(client, title="Остаётся")).json()["id"]
    removed_id = (await upload(client, title="Удаляется")).json()["id"]
    add_alert(sync_session, kept_id, message="Остаётся")
    add_alert(sync_session, removed_id, message="Уходит")

    await client.delete(f"/files/{removed_id}")

    assert [item["message"] for item in (await client.get("/alerts")).json()] == ["Остаётся"]
