import logging
import sys

from celery.signals import setup_logging, worker_process_init, worker_process_shutdown

from app.logging import configure_logging
from app.worker.app import celery_app
from app.worker.task import initialize_worker, shutdown_worker


def configure_worker_logging(
    loglevel: int | None = None, logfile: str | None = None, **kwargs: object
) -> None:
    configure_logging(
        service="worker", level=logging.INFO if loglevel is None else loglevel, logfile=logfile
    )


def main() -> None:
    setup_logging.connect(configure_worker_logging, weak=False)
    worker_process_init.connect(initialize_worker, weak=False)
    worker_process_shutdown.connect(shutdown_worker, weak=False)
    try:
        celery_app.worker_main(["worker", *sys.argv[1:]])
    finally:
        shutdown_worker()


if __name__ == "__main__":
    main()
