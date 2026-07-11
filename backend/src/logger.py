import logging

from src.config import Settings


def init_logging(settings: Settings) -> None:
    logging.basicConfig(
        format="[%(asctime)s] %(levelname)s in %(module)s: %(message)s",
        level=settings.LOG_LEVEL,
        force=True
    )
