"""Health checks.

/health     -> is the API process running? (never touches the database)
/health/db  -> can the API reach PostgreSQL? (runs SELECT 1)
"""

import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import DatabaseNotConfiguredError, get_engine

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/health/db")
def health_db():
    try:
        with get_engine().connect() as connection:
            connection.execute(text("SELECT 1"))
    except DatabaseNotConfiguredError:
        return JSONResponse(status_code=503, content={"status": "error", "database": "not configured"})
    except SQLAlchemyError:
        # Full details go to the server log only; clients never see connection info.
        logger.exception("Database health check failed")
        return JSONResponse(status_code=503, content={"status": "error", "database": "unreachable"})
    return {"status": "ok", "database": "connected"}
