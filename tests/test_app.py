"""
Tests for every feature in app.py.
Fixtures (db_session, fake_input, ...) come from tests/conftest.py.
"""

from sqlalchemy import select

from app import create_account
from models import User


# 1. Create account
def test_create_account_saves_user(db_session, fake_input):
    fake_input("alice", "secret", "secret")

    user = create_account()

    assert user.username == "alice"
    # Ensures that a user that succesfully creates an account gets saved into the database
    assert db_session.scalar(select(User).where(User.username == "alice")) is not None


def test_create_account_mismatched_passwords(db_session, fake_input):
    # This is the input that's going into the test
    fake_input("alice", "secret", "different")
    # Checks that create account with different passwords is none
    assert create_account() is None
    assert db_session.scalar(select(User)) is None

