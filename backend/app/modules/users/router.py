"""User endpoints: "who am I", and deleting your own account."""

import logging

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import delete, select

from app.core.database import DbSession
from app.modules.auth.dependencies import CurrentUser
from app.modules.auth.security import verify_password
from app.modules.resumes import storage
from app.modules.resumes.models import Resume
from app.modules.users.models import User
from app.modules.users.schemas import DeleteAccountRequest, UserPublic

router = APIRouter(prefix="/users", tags=["users"])
logger = logging.getLogger(__name__)


@router.get("/me", response_model=UserPublic)
def read_current_user(current_user: CurrentUser):
    return current_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(body: DeleteAccountRequest, current_user: CurrentUser, db: DbSession):
    """Delete the account and everything in it: resumes, files, profiles and match history.

    The password is asked again so a token left in an open tab can't delete the account.
    403, not 401, for a wrong password: the session itself is still valid.
    """
    if not verify_password(body.password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="That password isn't right.")
    keys = list(db.scalars(select(Resume.storage_key).where(Resume.user_id == current_user.id)))
    # One SQL DELETE: every table below users cascades in the database
    # (resumes, resume files, profile revisions, match runs and results).
    db.execute(delete(User).where(User.id == current_user.id))
    db.commit()
    for key in keys:  # files kept on disk ("local" storage); a no-op for the database backend
        try:
            storage.delete_file(db, key)
        except OSError:
            logger.exception("Account deleted, but stored file %s could not be removed", key)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
