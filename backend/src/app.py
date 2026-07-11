"""ASGI entrypoint for uvicorn."""

from src.application import create_app

app = create_app()
