"""Mark work cut off by a server restart as failed.

Run from backend/, while NO API process is running:   python -m app.recovery

Resume parsing runs as a background task and matching runs inside the request,
both in the API process. If that process stops mid-way (deploy, restart, crash),
the resume stays "uploaded"/"processing", or the run "pending"/"processing",
for ever. This marks them "failed" with a message the candidate can act on.

Only run it before the API starts (the deployment guide runs it right after the
migrations): while the API is running, these states mean work in progress.
Safe to run repeatedly; nothing is deleted, and no file or result is touched.
"""

import logging
import sys
from datetime import UTC, datetime

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.config import check_settings, get_settings
from app.core.database import _session_factory
from app.core.logging_config import configure_logging
from app.modules.matching.models import MatchRun, MatchRunStatus
from app.modules.resumes.models import Resume, ResumeStatus
from app.modules.resumes.parsing.extractors import FailureCode

# Named explicitly: run with "python -m", __name__ is "__main__", outside the "app" logs.
logger = logging.getLogger("app.recovery")

RESUME_INTERRUPTED_MESSAGE = (
    "Reading this resume was interrupted by a server restart. Please delete it and upload it again."
)
RUN_INTERRUPTED_MESSAGE = "This matching run was interrupted by a server restart. Please run matching again."


def recover_interrupted_work(db: Session) -> tuple[int, int]:
    """Fail every unfinished resume and matching run. Returns (resumes, runs) changed."""
    resumes = db.execute(
        update(Resume)
        .where(Resume.status.in_([ResumeStatus.UPLOADED.value, ResumeStatus.PROCESSING.value]))
        .values(
            status=ResumeStatus.FAILED.value,
            failure_code=FailureCode.INTERRUPTED,
            failure_message=RESUME_INTERRUPTED_MESSAGE,
        )
    ).rowcount
    # Unfinished runs never have results: they are saved with the "completed" status,
    # in one transaction, so a stopped run left nothing behind.
    runs = db.execute(
        update(MatchRun)
        .where(MatchRun.status.in_([MatchRunStatus.PENDING.value, MatchRunStatus.PROCESSING.value]))
        .values(
            status=MatchRunStatus.FAILED.value,
            failure_message=RUN_INTERRUPTED_MESSAGE,
            completed_at=datetime.now(UTC),
        )
    ).rowcount
    db.commit()
    return resumes, runs


def main() -> int:
    settings = get_settings()
    check_settings(settings)
    configure_logging(settings)
    session = _session_factory()()
    try:
        resumes, runs = recover_interrupted_work(session)
    finally:
        session.close()
    logger.info("Interrupted work marked as failed: %d resume(s), %d matching run(s)", resumes, runs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
