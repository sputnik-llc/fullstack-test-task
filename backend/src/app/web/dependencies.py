from typing import Annotated

from fastapi import Depends, Request

from app.services.alerts import AlertService
from app.services.files import FileService


def get_file_service(request: Request) -> FileService:
    return request.app.state.file_service


def get_alert_service(request: Request) -> AlertService:
    return request.app.state.alert_service


FileServiceDependency = Annotated[FileService, Depends(get_file_service)]
AlertServiceDependency = Annotated[AlertService, Depends(get_alert_service)]
