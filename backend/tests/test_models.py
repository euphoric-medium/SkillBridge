"""Checks the User model's table definition (no database connection needed)."""

import app.models  # noqa: F401
from app.core.database import Base


def test_users_table_columns():
    users = Base.metadata.tables["users"]
    assert set(users.columns.keys()) == {
        "id", "email", "display_name", "password_hash", "is_active", "created_at", "updated_at",
    }
    assert users.c.id.primary_key
    assert not users.c.email.nullable


def test_email_has_unique_index():
    users = Base.metadata.tables["users"]
    email_indexes = [ix for ix in users.indexes if [c.name for c in ix.columns] == ["email"]]
    assert len(email_indexes) == 1 and email_indexes[0].unique
