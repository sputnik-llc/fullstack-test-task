from sqlalchemy import text


def test_storage_fixture(storage, tmp_path):
    assert storage.storage_dir == tmp_path

async def test_engine_fixture(engine):
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT 1"))

    assert result.scalar() == 1
