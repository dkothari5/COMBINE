"""
Tests for every feature in app.py.
Fixtures (db_session, ...) come from tests/conftest.py.
"""

from sqlalchemy import select

from app import (create_account, login, login_menu, enter_stat,
                 enter_stats_menu, parse_stat_value, STATS,
                 get_stats, view_stats_menu)
from models import User, Stat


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


# 3. Enter stats
def test_enter_stat_saves_stat(db_session):
    user = create_account("alice", "secret")

    enter_stat(user, "bench_press", 225)

    # Checks that the stat was saved with the right category
    stat = db_session.scalar(select(Stat).where(Stat.user_id == user.id))
    assert stat.name == "bench_press"
    assert stat.category == "strength"
    assert stat.value == 225


def test_enter_stat_updates_existing(db_session):
    user = create_account("alice", "secret")

    enter_stat(user, "bench_press", 225)
    enter_stat(user, "bench_press", 245)

    # Checks that entering the same stat again updates it instead of duplicating it
    stats = db_session.scalars(select(Stat).where(Stat.user_id == user.id)).all()
    assert len(stats) == 1
    assert stats[0].value == 245


def test_parse_stat_value():
    # Decimal stats must be numbers greater than 0
    assert parse_stat_value("4.55", "decimal") == 4.55
    assert parse_stat_value("0", "decimal") is None
    assert parse_stat_value("-3", "decimal") is None
    assert parse_stat_value("fast", "decimal") is None
    # Whole-number stats can be 0 but not negative or decimals
    assert parse_stat_value("0", "whole") == 0
    assert parse_stat_value("12", "whole") == 12
    assert parse_stat_value("-1", "whole") is None
    assert parse_stat_value("2.5", "whole") is None
    # Mile time is typed as M:SS and saved in seconds
    assert parse_stat_value("6:30", "minutes") == 390
    assert parse_stat_value("6:75", "minutes") is None
    assert parse_stat_value("6.5", "minutes") is None


def test_enter_stats_menu_saves_all_stats(db_session, monkeypatch, capsys):
    user = create_account("alice", "secret")

    # One valid answer per stat, with one bad answer for the 40 yard dash first
    responses = iter(["73", "205.5", "abc", "4.6", "21.5", "1.6", "4.3",
                      "225", "12", "405", "315",
                      "30", "34", "6:30", "1"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(responses))

    enter_stats_menu(user)

    # Checks that the bad answer was rejected
    assert "Please enter a number greater than 0." in capsys.readouterr().out

    # Checks that every stat was saved
    stats = db_session.scalars(select(Stat).where(Stat.user_id == user.id)).all()
    assert len(stats) == len(STATS)
    saved = {stat.name: stat.value for stat in stats}
    assert saved["height"] == 73
    assert saved["body_weight"] == 205.5
    assert saved["40_yard_dash"] == 4.6
    assert saved["pull_ups"] == 12
    assert saved["mile_time"] == 390
    assert saved["significant_injuries"] == 1



# 3b. View stats
def test_get_stats_returns_only_users_stats(db_session):
    alice = create_account("alice", "secret")
    bob = create_account("bob", "secret")
    enter_stat(alice, "bench_press", 225)
    enter_stat(bob, "bench_press", 315)

    # Checks that alice only sees her own stats
    assert get_stats(alice) == {"bench_press": 225}


def test_view_stats_menu_prints_stats(db_session, capsys):
    user = create_account("alice", "secret")
    enter_stat(user, "bench_press", 225)
    enter_stat(user, "40_yard_dash", 4.55)
    enter_stat(user, "mile_time", 390)
    enter_stat(user, "height", 73)
    enter_stat(user, "body_weight", 205.5)

    view_stats_menu(user)
    out = capsys.readouterr().out

    # Checks that stats are shown with units and mile time as M:SS
    assert "Bench press (1 rep max): 225 lbs" in out
    assert "40 yard dash: 4.55 seconds" in out
    assert "Mile time: 6:30" in out
    assert "Height: 73 inches" in out
    assert "Body weight: 205.5 lbs" in out
    # Checks that missing stats are marked as not entered
    assert "Squat (1 rep max): not entered" in out
