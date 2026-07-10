from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import alerts, files
from src.core.config import CORS_ORIGINS

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(files.router)
app.include_router(alerts.router)
