"""
Tests for every feature in app.py.
Fixtures (db_session, ...) come from tests/conftest.py.
"""

from sqlalchemy import select

from app import create_account, login, login_menu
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
# 2. Login
def test_login_correct_credentials(db_session):
    # Creates a user in the database
    db_session.add(User(username="alice", password="secret"))
    db_session.commit()

    # Checks that the correct credentials return the user
    user = login("alice", "secret")
    assert user is not None
    assert user.username == "alice"


def test_login_incorrect_password(db_session):
    db_session.add(User(username="alice", password="secret"))
    db_session.commit()

    # Checks that an incorrect password is rejected
    assert login("alice", "wrongpassword") is None


def test_login_incorrect_username(db_session):
    db_session.add(User(username="alice", password="secret"))
    db_session.commit()

    # Checks that an incorrect username is rejected
    assert login("bob", "secret") is None


def test_login_both_incorrect(db_session):
    db_session.add(User(username="alice", password="secret"))
    db_session.commit()
    # Checks that a incorrect username and password is rejected
    assert login("bob", "wrongpassword") is None


def test_login_retry(db_session, monkeypatch, capsys):
    db_session.add(User(username="alice", password="secret"))
    db_session.commit()

    # Simulates an incorrect login followed by a correct login
    responses = iter(["alice", "wrongpassword",
                      "alice", "secret"])
    monkeypatch.setattr("builtins.input",
                        lambda prompt: next(responses))

    user = login_menu()

    # Checks that the error message was displayed
    assert "Invalid username and/or password" in capsys.readouterr().out

    # Checks that the second login succeeded
    assert user is not None
    assert user.username == "alice"