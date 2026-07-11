"""Backward-compatible Celery entry for compose/docs."""

from src.worker.app import celery_app
from src.worker.jobs import process_uploaded_file

# Keep historical names importable but unused in new flow
scan_file_for_threats = process_uploaded_file

__all__ = ["celery_app", "process_uploaded_file", "scan_file_for_threats"]
