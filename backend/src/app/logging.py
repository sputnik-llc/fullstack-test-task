import json
import logging
from logging.config import dictConfig


class JsonFormatter(logging.Formatter):
    def __init__(self, service: str) -> None:
        super().__init__()
        self.service = service

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {}
        event_data = getattr(record, "event_data", None)
        if isinstance(event_data, dict):
            payload.update(event_data)
        payload.update(
            level=record.levelname,
            logger=record.name,
            message=record.getMessage(),
            service=self.service,
        )
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def logging_config(
    service: str, level: int | str = logging.INFO, logfile: str | None = None
) -> dict[str, object]:
    handler: dict[str, object] = {"formatter": "json"}
    if logfile is None:
        handler.update({"class": "logging.StreamHandler", "stream": "ext://sys.stderr"})
    else:
        handler.update({"class": "logging.FileHandler", "filename": logfile, "encoding": "utf-8"})
    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {"json": {"()": "app.logging.JsonFormatter", "service": service}},
        "handlers": {"json": handler},
        "root": {"handlers": ["json"], "level": level},
        "loggers": {
            name: {"handlers": [], "level": level, "propagate": True}
            for name in (
                "uvicorn",
                "uvicorn.error",
                "uvicorn.access",
                "uvicorn.asgi",
                "celery",
                "celery.task",
                "celery.redirected",
            )
        },
    }


def configure_logging(
    service: str, level: int | str = logging.INFO, logfile: str | None = None
) -> None:
    dictConfig(logging_config(service, level, logfile))
