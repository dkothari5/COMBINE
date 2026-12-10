"""
Code to fill the database with sample data.
app.py calls seed() every time the app starts, or run it directly with: python seed.py
Anything that is already in the database is skipped, so it is safe to run more than once.
"""

from sqlalchemy import select

from database import init_db, session
from models import User, Stat, Challenge, Message
from app import create_account, enter_stat, log_exercise, seed_exercises


# Every sample athlete: account info, combine stats and a few logged workouts.
# Times are in seconds (mile_time 390 = 6:30), weights in lbs, jumps in inches.
USERS = [
    {
        "username": "dylan",
        "password": "dylan123",
        "age": 20,
        "sex": "M",
        "stats": {
            "height": 72, "body_weight": 185,
            "40_yard_dash": 4.55, "top_speed": 21.5, "10_yard_dash": 1.6,
            "5_10_5": 4.3,
            "bench_press": 245, "pull_ups": 15, "deadlift": 405, "squat": 335,
            "countermovement_jump": 31, "running_vertical_jump": 36,
            "mile_time": 375,
            "significant_injuries": 1,
        },
        "workouts": [
            ("Flying Tens", {"sets": 6, "time": 0.95}),
            ("Squat", {"sets": 5, "reps": 5, "weight": 295}),
            ("Approach Jumps", {"reps": 12, "distance": 37}),
        ],
    },
    {
        "username": "fletcher",
        "password": "fletcher123",
        "age": 21,
        "sex": "M",
        "stats": {
            "height": 74, "body_weight": 200,
            "40_yard_dash": 4.7, "top_speed": 20.5, "10_yard_dash": 1.65,
            "5_10_5": 4.45,
            "bench_press": 275, "pull_ups": 12, "deadlift": 455, "squat": 385,
            "countermovement_jump": 28, "running_vertical_jump": 33,
            "mile_time": 405,
            "significant_injuries": 0,
        },
        "workouts": [
            ("Bench Press", {"sets": 5, "reps": 5, "weight": 245}),
            ("Deadlift", {"sets": 3, "reps": 3, "weight": 475}),
            ("Interval Runs", {"sets": 8, "distance": 400, "time": 80}),
            ("Sauna", {"time": 15}),
        ],
    },
    {
        "username": "maya",
        "password": "maya12345",
        "age": 19,
        "sex": "F",
        "stats": {
            "height": 66, "body_weight": 140,
            "40_yard_dash": 5.1, "top_speed": 18.5, "10_yard_dash": 1.8,
            "5_10_5": 4.6,
            "bench_press": 115, "pull_ups": 10, "deadlift": 245, "squat": 205,
            "countermovement_jump": 22, "running_vertical_jump": 26,
            "mile_time": 340,
            "significant_injuries": 0,
        },
        "workouts": [
            ("Interval Runs", {"sets": 6, "distance": 800, "time": 165}),
            ("Pull Ups", {"sets": 4, "reps": 8}),
            ("Lateral Jumps", {"sets": 4, "reps": 45}),
        ],
    },
    {
        "username": "jordan",
        "password": "jordan123",
        "age": 23,
        "sex": "M",
        "stats": {
            "height": 70, "body_weight": 175,
            "40_yard_dash": 4.45, "top_speed": 22.3, "10_yard_dash": 1.55,
            "5_10_5": 4.1,
            "bench_press": 205, "pull_ups": 18, "deadlift": 365, "squat": 315,
            "countermovement_jump": 34, "running_vertical_jump": 40,
            "mile_time": 420,
            "significant_injuries": 2,
        },
        "workouts": [
            ("Resisted Sprints", {"sets": 8, "distance": 25, "weight": 70}),
            ("Pogos", {"sets": 5, "reps": 30}),
            ("Normatec", {"time": 30}),
        ],
    },
    {
        "username": "sam",
        "password": "sam12345",
        "age": 18,
        "sex": "F",
        "stats": {
            "height": 68, "body_weight": 150,
            "40_yard_dash": 5.0, "top_speed": 19.0, "10_yard_dash": 1.75,
            "5_10_5": 4.5,
            "bench_press": 125, "pull_ups": 8, "deadlift": 275, "squat": 225,
            "countermovement_jump": 24, "running_vertical_jump": 28,
            "mile_time": 360,
            "significant_injuries": 1,
        },
        "workouts": [
            ("Single Leg Bounds", {"reps": 20, "distance": 8.5}),
            ("Squat", {"sets": 4, "reps": 6, "weight": 185}),
        ],
    },
]

# (challenger, opponent, exercise, winner or None if not finished)
CHALLENGES = [
    ("dylan", "fletcher", "40 yard dash", "dylan"),
    ("fletcher", "dylan", "Bench press", "fletcher"),
    ("maya", "sam", "Mile time", None),
    ("jordan", "dylan", "Running vertical jump", None),
]

# (sender, receiver, text)
MESSAGES = [
    ("dylan", "fletcher", "Good lift today, that deadlift was moving."),
    ("fletcher", "dylan", "Thanks! Rematch on the 40 next week?"),
    ("dylan", "fletcher", "You're on."),
    ("maya", "sam", "Want to do intervals together on Saturday?"),
    ("sam", "maya", "Yes! Track at 9?"),
    ("jordan", "dylan", "I accepted your jump challenge, get ready."),
]


def seed_users():
    """Create each sample user with their stats and workouts. Returns {username: User}."""
    users = {}
    for data in USERS:
        user = session.scalar(select(User).where(User.username == data["username"]))
        if user is None:
            user = create_account(data["username"], data["password"])
        elif session.scalar(select(Stat).where(Stat.user_id == user.id)) is not None:
            # Skips users that already have their stats
            users[user.username] = user
            continue

        user.age = data["age"]
        user.sex = data["sex"]
        session.commit()

        # enter_stat also recalculates the user's ratings
        for name, value in data["stats"].items():
            enter_stat(user, name, value)

        # log_exercise adds training boosts and updates personal records
        for exercise_name, values in data["workouts"]:
            log_exercise(user, exercise_name, values)

        users[user.username] = user
    return users


def seed_challenges(users):
    """Add the sample challenges if there are none yet."""
    if session.scalar(select(Challenge)) is not None:
        return
    for challenger, opponent, exercise, winner in CHALLENGES:
        session.add(Challenge(
            challenger_id=users[challenger].id,
            opponent_id=users[opponent].id,
            exercise=exercise,
            winner_id=users[winner].id if winner else None,
        ))
    session.commit()


def seed_messages(users):
    """Add the sample messages if there are none yet."""
    if session.scalar(select(Message)) is not None:
        return
    for sender, receiver, text in MESSAGES:
        session.add(Message(
            sender_id=users[sender].id,
            receiver_id=users[receiver].id,
            text=text,
        ))
    session.commit()


def seed():
    """Add all of the sample data that isn't in the database yet."""
    init_db()
    seed_exercises()
    users = seed_users()
    seed_challenges(users)
    seed_messages(users)


if __name__ == "__main__":
    seed()
    print("Sample data added!")
