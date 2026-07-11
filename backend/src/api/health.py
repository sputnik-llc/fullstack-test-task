from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from src.api.deps import SessionDep

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(session: SessionDep):
    """Readiness probe: ok only if the database answers."""
    try:
        await session.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(status_code=503, content={"status": "unavailable"})
    return {"status": "ok"}
