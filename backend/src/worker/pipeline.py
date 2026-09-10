from celery import chain
from celery.canvas import Signature

from src.worker.tasks import create_file_alert, extract_file_metadata, scan_file_for_threats


def build_processing_chain(file_id: str) -> Signature:
    return chain(
        scan_file_for_threats.si(file_id),
        extract_file_metadata.si(file_id),
        create_file_alert.si(file_id),
    )
