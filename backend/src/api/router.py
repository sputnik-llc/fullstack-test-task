from fastapi import APIRouter

from api.endpoints.alert import router as alert_router
from api.endpoints.file import router as file_router

api_router = APIRouter(prefix="/api")

api_router.include_router(alert_router, prefix="/alert", tags=["Alert"])
api_router.include_router(file_router, prefix="/file", tags=["File"])
