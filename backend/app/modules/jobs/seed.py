"""Load the SAMPLE job listings into the catalogue.

Run from backend/:   python -m app.modules.jobs.seed

Safe to run repeatedly: listings are matched on (source, external_id) and
updated in place, so no duplicates are created and job ids stay the same.
Refuses to run when APP_ENV=production.
"""

import sys

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import _session_factory
from app.modules.jobs.sample_jobs import SAMPLE_JOBS
from app.modules.jobs.schemas import JobIn
from app.modules.jobs.service import upsert_job

SAMPLE_SOURCE = "SkillBridge sample data"


def seed_sample_jobs(db: Session) -> tuple[int, int]:
    """Validate and upsert every sample job. Returns (created, updated)."""
    listings = [JobIn.model_validate(item) for item in SAMPLE_JOBS]  # all-or-nothing validation
    created = updated = 0
    for listing in listings:
        _, is_new = upsert_job(db, listing, source_name=SAMPLE_SOURCE, is_sample=True)
        created += is_new
        updated += not is_new
    db.commit()
    return created, updated


def main() -> int:
    if get_settings().app_env == "production":
        print("Refusing to load sample jobs: APP_ENV is production.")
        return 1
    session = _session_factory()()
    try:
        created, updated = seed_sample_jobs(session)
    finally:
        session.close()
    print(f"Sample jobs loaded: {created} created, {updated} updated (source: {SAMPLE_SOURCE}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
