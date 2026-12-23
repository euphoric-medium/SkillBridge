"""FastAPI application entry point.

Development:  uvicorn app.main:app --reload   (from the backend/ folder)
Deployment:   see docs/DEPLOYMENT.md
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import check_settings, get_settings
from app.core.logging_config import configure_logging


def create_app() -> FastAPI:
    settings = get_settings()
    check_settings(settings)  # unsafe deployment settings stop the app here, at startup
    configure_logging(settings)
    app = FastAPI(title=settings.app_name)

    # Allow the React (Vite) frontend to call the API from the browser.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)
    return app


app = create_app()
