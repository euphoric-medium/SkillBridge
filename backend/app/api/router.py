"""Collects every route module into one router that main.py mounts.

/health stays at the root (for uptime checks); feature endpoints live under
/api/v1 so a future /api/v2 can sit beside them.
"""

from fastapi import APIRouter

from app.api.routes import health
from app.modules.auth.router import router as auth_router
from app.modules.jobs.router import router as jobs_router
from app.modules.matching.router import router as matching_router
from app.modules.profiles.router import router as profiles_router
from app.modules.resumes.router import router as resumes_router
from app.modules.users.router import router as users_router

api_router = APIRouter()
api_router.include_router(health.router)

v1_router = APIRouter(prefix="/api/v1")
v1_router.include_router(auth_router)
v1_router.include_router(users_router)
v1_router.include_router(resumes_router)
v1_router.include_router(profiles_router)
v1_router.include_router(jobs_router)
v1_router.include_router(matching_router)
api_router.include_router(v1_router)
