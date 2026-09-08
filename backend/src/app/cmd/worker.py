import sys

from app.worker.app import celery_app


def main() -> None:
    celery_app.worker_main(["worker", *sys.argv[1:]])


if __name__ == "__main__":
    main()
