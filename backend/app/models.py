"""Imports every ORM model so they are registered on Base.metadata.

Alembic imports this file to see all tables. When you add a new module with
models, add one import line here.
"""

from app.modules.jobs.models import Job, JobSkill  # noqa: F401
from app.modules.matching.models import MatchResult, MatchRun  # noqa: F401
from app.modules.resumes.models import ProfileRevision, Resume, ResumeFile  # noqa: F401
from app.modules.users.models import User  # noqa: F401
