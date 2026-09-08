import sys

from celery.signals import worker_process_init, worker_process_shutdown

from app.worker.app import celery_app
from app.worker.task import initialize_worker, shutdown_worker


def main() -> None:
    worker_process_init.connect(initialize_worker, weak=False)
    worker_process_shutdown.connect(shutdown_worker, weak=False)
    try:
        celery_app.worker_main(["worker", *sys.argv[1:]])
    finally:
        shutdown_worker()


if __name__ == "__main__":
    main()
