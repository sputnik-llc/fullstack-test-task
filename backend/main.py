import uvicorn

from alembic import command, config


if __name__ == "__main__":
    from src.app import app

    alembic_cfg = config.Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")

    uvicorn.run(
        app,
        host=app.state.settings.SERVICE_HOST,
        port=app.state.settings.SERVICE_PORT,
    )
