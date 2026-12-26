"""FastAPI application entry point.

Development:  uvicorn app.main:app --reload   (from the backend/ folder)
Deployment:   see docs/DEPLOYMENT.md
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import check_settings, get_settings
from app.core.limits import MULTIPART_OVERHEAD_BYTES, BodySizeLimitMiddleware
from app.core.logging_config import configure_logging
from app.core.migrations import check_database_schema
from app.core.rate_limit import RateLimitMiddleware
from app.core.security_headers import SecurityHeadersMiddleware
from app.modules.auth.security import PasswordHashingBusyError

BUSY_RETRY_SECONDS = 5


def create_app() -> FastAPI:
    settings = get_settings()
    check_settings(settings)  # unsafe deployment settings stop the app here, at startup
    if settings.is_deployed:
        check_database_schema()  # and an out-of-date database stops it too
    configure_logging(settings)
    # The interactive API docs are for development only.
    docs = {} if not settings.is_deployed else {"docs_url": None, "redoc_url": None, "openapi_url": None}
    app = FastAPI(title=settings.app_name, **docs)

    # Bodies larger than the biggest allowed upload are refused as they arrive.
    # Added before CORS so the 413 still carries CORS headers for the browser.
    app.add_middleware(
        BodySizeLimitMiddleware,
        max_bytes=settings.resume_max_size_bytes + MULTIPART_OVERHEAD_BYTES,
        # The same words the upload route uses for a file just over the limit.
        message=f"The file is larger than the {settings.resume_max_size_mb} MB limit.",
    )

    # Too many sign-ins, uploads or matches from one client get a 429 before the
    # body is read. Also inside CORS, so the browser can read the 429.
    app.add_middleware(RateLimitMiddleware)

    # Allow the React (Vite) frontend to call the API from the browser.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,  # the token travels in a header; no cookies are used
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Outermost, so every response gets the headers, including 413, 429 and CORS answers.
    app.add_middleware(SecurityHeadersMiddleware, hsts=settings.is_deployed)

    app.include_router(api_router)

    @app.exception_handler(PasswordHashingBusyError)
    def hashing_busy(request: Request, error: PasswordHashingBusyError) -> JSONResponse:
        # Too many sign-ins at the same moment: a short wait, not a failure.
        return JSONResponse(
            status_code=503,
            content={"detail": "SkillBridge is busy signing other people in. Please try again in a few seconds."},
            headers={"Retry-After": str(BUSY_RETRY_SECONDS)},
        )

    return app


app = create_app()
