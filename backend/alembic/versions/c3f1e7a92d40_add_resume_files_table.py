"""add resume_files table

Revision ID: c3f1e7a92d40
Revises: 8449947eb807
Create Date: 2026-12-26 01:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c3f1e7a92d40'
down_revision: Union[str, Sequence[str], None] = '8449947eb807'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Resume file contents, for RESUME_STORAGE_BACKEND=database. A resume's file row
    # goes when the resume does.
    op.create_table(
        'resume_files',
        sa.Column('storage_key', sa.String(length=64), nullable=False),
        sa.Column('data', sa.LargeBinary(), nullable=False),
        sa.ForeignKeyConstraint(['storage_key'], ['resumes.storage_key'],
                                name=op.f('fk_resume_files_storage_key_resumes'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('storage_key', name=op.f('pk_resume_files')),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('resume_files')
