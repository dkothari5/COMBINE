"""
Tests for every feature in app.py.
Fixtures (db_session, ...) come from tests/conftest.py.
"""

from sqlalchemy import select


from app import (create_account, login, login_menu, enter_stat,
                 enter_stats_menu, parse_stat_value, STATS,
                 get_stats, view_stats_menu, get_meta_scores, view_meta_scores_menu,
                 log_exercise, log_exercise_menu)
from models import User, Stat, Score, ExerciseQuantity
from training import EXERCISES

from ratings import (
    calculate_rating,
    speed_rating,
    agility_rating,
    strength_rating,
    jump_rating,
    stamina_rating,
    injury_rating,
    overall_rating
)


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
# View meta scores (Dylan)

def test_calculate_rating_limits():
    # Checks that ratings stay between 1 and 100
    assert calculate_rating(24, 10, 24) == 100
    assert calculate_rating(10, 10, 24) == 1

    # Checks that measurements outside the range are capped
    assert calculate_rating(30, 10, 24) == 100
    assert calculate_rating(5, 10, 24) == 1

    # Checks that lower values produce higher reversed ratings
    assert calculate_rating(4.2, 4.2, 7, True) == 100
    assert calculate_rating(7, 4.2, 7, True) == 1


def test_speed_rating():
    # Checks the maximum and minimum speed ratings
    assert speed_rating(4.2, 1.4, 24) == 100
    assert speed_rating(7, 2.5, 10) == 1

    # Checks that faster measurements produce a higher rating
    assert speed_rating(4.5, 1.6, 22) > speed_rating(5.5, 2, 17)


def test_agility_rating():
    # Checks that faster shuttle times earn higher ratings
    assert agility_rating(3.8) == 100
    assert agility_rating(6.5) == 1
    assert agility_rating(4.5) > agility_rating(5.5)


def test_strength_rating():
    # Checks the maximum relative strength rating
    assert strength_rating(450, 30, 300, 375, 150) == 100

    # Checks that identical lifting-to-body-weight ratios
    # result in identical strength ratings
    athlete1 = strength_rating(300, 12, 150, 225, 150)
    athlete2 = strength_rating(400, 12, 200, 300, 200)

    assert athlete1 == athlete2


def test_jump_rating():
    # Checks the maximum and minimum jump ratings
    assert jump_rating(45, 40) == 100
    assert jump_rating(10, 8) == 1

    # Checks that higher jumps produce higher ratings
    assert jump_rating(35, 30) > jump_rating(20, 15)


def test_stamina_rating():
    # Checks the maximum and minimum stamina ratings
    assert stamina_rating(240) == 100
    assert stamina_rating(720) == 1

    # Checks that faster mile times produce higher ratings
    assert stamina_rating(300) > stamina_rating(420)


def test_injury_rating():
    # Checks that fewer injuries produce higher ratings
    assert injury_rating(0) == 100
    assert injury_rating(10) == 1
    assert injury_rating(1) > injury_rating(5)


def test_overall_rating():
    # Checks that all perfect category ratings produce a perfect overall rating
    assert overall_rating(100, 100, 100, 100, 100, 100) == 100

    # Checks that all minimum ratings produce a minimum overall rating
    assert overall_rating(1, 1, 1, 1, 1, 1) == 1

    # Checks that the weighted average is calculated correctly
    assert overall_rating(80, 70, 90, 60, 75, 100) == 77
def test_get_meta_scores(db_session):
    user = create_account("alice", "secret")

    # Enters all measurements at their maximum rating benchmarks
    measurements = {
        "height": 72,
        "body_weight": 150,
        "40_yard_dash": 4.2,
        "10_yard_dash": 1.4,
        "top_speed": 24,
        "5_10_5": 3.8,
        "deadlift": 450,
        "pull_ups": 30,
        "bench_press": 300,
        "squat": 375,
        "running_vertical_jump": 45,
        "countermovement_jump": 40,
        "mile_time": 240,
        "significant_injuries": 0
    }

    # Saves each measurement to the test database
    for name, value in measurements.items():
        enter_stat(user, name, value)

    # Calculates the user's ratings
    ratings = get_meta_scores(user)

    # Checks that all seven ratings were calculated correctly
    assert ratings == {
        "speed": 100,
        "agility": 100,
        "strength": 100,
        "jump": 100,
        "stamina": 100,
        "injury": 100,
        "meta": 100
    }

    # Checks that all seven ratings were saved in the database
    scores = db_session.scalars(
        select(Score).where(Score.user_id == user.id)
    ).all()

    assert len(scores) == 7


def test_get_meta_scores_updates_existing(db_session):
    user = create_account("alice", "secret")

    # Creates an initial stamina rating
    enter_stat(user, "mile_time", 480)
    old_rating = get_meta_scores(user)["stamina"]

    # Updates the user's mile time
    enter_stat(user, "mile_time", 360)
    new_rating = get_meta_scores(user)["stamina"]

    # Checks that the faster mile improves the stamina rating
    assert new_rating > old_rating

    # Checks that the existing score was updated, not duplicated
    scores = db_session.scalars(
        select(Score).where(
            Score.user_id == user.id,
            Score.category == "stamina"
        )
    ).all()

    assert len(scores) == 1
    assert scores[0].rating == new_rating


def test_get_meta_scores_incomplete_stats(db_session):
    user = create_account("alice", "secret")

    # Enters only one of the three required speed measurements
    enter_stat(user, "40_yard_dash", 4.8)

    ratings = get_meta_scores(user)

    # Checks that incomplete categories are not given ratings
    assert "speed" not in ratings

    # Checks that the overall score is not calculated
    assert "meta" not in ratings


def test_get_meta_scores_user_isolation(db_session):
    alice = create_account("alice", "secret")
    bob = create_account("bob", "secret")

    # Gives both users different mile times
    enter_stat(alice, "mile_time", 300)
    enter_stat(bob, "mile_time", 600)

    # Checks that each user's rating uses their own measurements
    assert get_meta_scores(alice)["stamina"] > get_meta_scores(bob)["stamina"]


def test_view_meta_scores_menu(db_session, capsys):
    user = create_account("alice", "secret")

    # Enters a measurement that produces a perfect stamina rating
    enter_stat(user, "mile_time", 240)

    # Displays the user's ratings
    view_meta_scores_menu(user)

    # Captures the printed output
    output = capsys.readouterr().out

    # Checks that the stamina rating is displayed correctly
    assert "Stamina: 100/100" in output

    # Checks that missing ratings are displayed correctly
    assert "Speed: Not yet rated" in output
    assert "Overall Rating: Not yet rated" in output


# 4. Log exercises
# An average athlete with every stat entered, so every category has a rating
AVERAGE_ATHLETE = {
    "height": 72,
    "body_weight": 200,
    "40_yard_dash": 5.0,
    "10_yard_dash": 1.8,
    "top_speed": 18,
    "5_10_5": 4.8,
    "deadlift": 315,
    "pull_ups": 8,
    "bench_press": 185,
    "squat": 275,
    "running_vertical_jump": 26,
    "countermovement_jump": 22,
    "mile_time": 420,
    "significant_injuries": 2
}

def make_athlete(username="alice"):
    user = create_account(username, "secret")
    for name, value in AVERAGE_ATHLETE.items():
        enter_stat(user, name, value)
    return user


def test_log_exercise_saves_workout(db_session):
    user = make_athlete()

    log_exercise(user, "Squat", {"sets": 5, "reps": 5, "weight": 225})

    saved = db_session.scalar(select(ExerciseQuantity).where(ExerciseQuantity.user_id == user.id))
    assert (saved.sets, saved.reps, saved.weight) == (5, 5, 225)


def test_log_exercise_boosts_rating(db_session):
    user = make_athlete()
    before = get_meta_scores(user)["stamina"]

    log_exercise(user, "Interval Runs", {"sets": 8, "distance": 400, "time": 80})

    assert get_meta_scores(user)["stamina"] > before


def test_log_exercise_sets_new_personal_record(db_session):
    user = make_athlete()

    # 3 reps at 300 lbs is an estimated 330 lb squat, beating the 275 lb stat
    _, records = log_exercise(user, "Squat", {"sets": 3, "reps": 3, "weight": 300})

    assert records == [("squat", 275, 330)]
    assert get_stats(user)["squat"] == 330


def test_log_exercise_menu(db_session, monkeypatch, capsys):
    user = make_athlete()
    squat_number = str(list(EXERCISES).index("Squat") + 1)

    responses = iter([squat_number, "5", "5", "300"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(responses))

    log_exercise_menu(user)

    assert "Squat logged!" in capsys.readouterr().out
