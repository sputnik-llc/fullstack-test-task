"""Logging setup.

Plain stdlib logging with a consistent format. A request id (set by the
middleware in ``src/app.py``) is included when present so a single request can
be traced across the API and the worker logs.
"""

from __future__ import annotations

import contextvars
import logging
import sys

# Populated per-request by RequestIdMiddleware; "-" everywhere else (worker,
# startup).
request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")


class _RequestLogFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        record.request_id = request_id_var.get()
        return super().format(record)


def setup_logging(level: str | int = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        _RequestLogFormatter(
            "%(asctime)s %(levelname)-5s [%(name)s] request=%(request_id)s %(message)s"
        )
    )
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level)
    # Quiet down noisy libs.
    logging.getLogger("sqlalchemy.engine").setLevel("WARNING")
