"""
Tests for every feature in app.py.
Fixtures (db_session, ...) come from tests/conftest.py.
"""

from sqlalchemy import select

from app import create_account
from models import User


# 1. Create account
def test_create_account_saves_user(db_session):
    user = create_account("alice", "secret")

    assert user.username == "alice"
    # Ensures that a user that succesfully creates an account gets saved into the database
    assert db_session.scalar(select(User).where(User.username == "alice")) is not None


def test_create_account_duplicate_username(db_session):
    # Adds "alice" to the database first
    db_session.add(User(username="alice", password="secret"))
    db_session.commit()
    # Checks that creating another "alice" is None
    assert create_account("alice", "other1") is None
    assert len(db_session.scalars(select(User)).all()) == 1