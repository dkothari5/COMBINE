"""
The exercise catalog and the training boost algorithm for Log Exercises.

Every logged workout earns a small boost to one category's rating:

    boost = max_boost * quality * volume * freshness * headroom

quality   - 0.4 just for doing the work, up to 1.0 for an elite performance
volume    - 0 to 1: how much of a full session was done
freshness - 1 for the first time an exercise is logged today, then 0.5, 0.25, ...
headroom  - (100 - current rating) / 100, so a rating can never go over 100
"""

from ratings import calculate_rating


# The share of quality earned just for doing the exercise
BASE_CREDIT = 0.4

# 10 yards is 30 feet, so mph = 30 / seconds * 3600 / 5280 = 20.45 / seconds
FLYING_TEN_MPH = 20.4545

METERS_PER_MILE = 1609.34


def one_rep_max(values):
    """Epley formula: weight * (1 + reps / 30), counting at most 10 reps."""
    if values["reps"] <= 1:
        return values["weight"]
    return values["weight"] * (1 + min(values["reps"], 10) / 30)


LIFT_FIELDS = [
    ("sets", "Sets", "sets", "whole", 1, 20),
    ("reps", "Reps per set", "reps", "whole", 1, 50),
    ("weight", "Weight", "lbs", "decimal", 1, 1500),
]


def lift(minimum_ratio, maximum_ratio, record):
    """A barbell lift, rated on 1 rep max / body weight. 25 total reps is a full session."""
    return {
        "category": "strength",
        "max_boost": 4,
        "measure": one_rep_max,
        "per_body_weight": True,
        "range": (minimum_ratio, maximum_ratio),
        "volume": lambda v: v["sets"] * v["reps"] / 25,
        "fields": LIFT_FIELDS,
        "record": record,
    }


# Every exercise a user can log.
# category        - the meta score category the exercise boosts
# max_boost       - the most points one session can add to a rating of 0
# measure         - the number that shows how well the workout went
# per_body_weight - divide measure by body weight before rating it
# range           - (worst, best[, lower_is_better]) for measure, like ratings.py
# volume          - how much of a full session was done (1 = full session)
# fields          - what the user is asked: (column, label, unit, kind, lowest, highest)
#                   column is where it is saved in ExerciseQuantity
# record          - the stat that measure can beat as a new personal record
EXERCISES = {
    # SPEED
    "Resisted Sprints": {
        "category": "speed",
        "max_boost": 3,
        "measure": lambda v: v["weight"],
        "per_body_weight": True,
        "range": (0.1, 0.8),
        "volume": lambda v: v["sets"] * v["distance"] / 200,
        "fields": [
            ("sets", "Number of sprints", "sprints", "whole", 1, 50),
            ("distance", "Distance of each sprint", "yards", "decimal", 5, 100),
            ("weight", "Sled weight", "lbs", "decimal", 1, 500),
        ],
    },
    "Flying Tens": {
        "category": "speed",
        "max_boost": 4,
        "measure": lambda v: FLYING_TEN_MPH / v["time"],
        "range": (10, 24),
        "volume": lambda v: v["sets"] / 6,
        "fields": [
            ("sets", "Number of sprints", "sprints", "whole", 1, 30),
            # 0.7 seconds is about 29 mph, faster than anyone has ever run
            ("time", "Best flying ten time", "seconds", "decimal", 0.7, 5),
        ],
        "record": "top_speed",
    },
    "Single Leg Bounds": {
        "category": "speed",
        "max_boost": 3,
        "measure": lambda v: v["distance"],
        "range": (4, 11),
        "volume": lambda v: v["reps"] / 20,
        "fields": [
            ("reps", "Bounds per leg", "bounds", "whole", 1, 100),
            ("distance", "Best bound distance", "feet", "decimal", 1, 20),
        ],
    },
    # AGILITY
    "Lateral Jumps": {
        "category": "agility",
        "max_boost": 4,
        "measure": lambda v: v["reps"],
        "range": (20, 70),
        "volume": lambda v: v["sets"] / 4,
        "fields": [
            ("sets", "Rounds of 30 seconds", "rounds", "whole", 1, 20),
            ("reps", "Best jumps in 30 seconds", "jumps", "whole", 1, 120),
        ],
    },
    # STRENGTH
    "Squat": lift(0.5, 2.5, "squat"),
    "Deadlift": lift(0.5, 3.0, "deadlift"),
    "Bench Press": lift(0.25, 2.0, "bench_press"),
    "Pull Ups": {
        "category": "strength",
        "max_boost": 4,
        "measure": lambda v: v["reps"],
        "range": (0, 30),
        "volume": lambda v: v["sets"] * v["reps"] / 40,
        "fields": [
            ("sets", "Sets", "sets", "whole", 1, 20),
            ("reps", "Reps per set", "reps", "whole", 1, 100),
        ],
        "record": "pull_ups",
    },
    # JUMP
    "Approach Jumps": {
        "category": "jump",
        "max_boost": 4,
        "measure": lambda v: v["distance"],
        "range": (10, 45),
        "volume": lambda v: v["reps"] / 12,
        "fields": [
            ("reps", "Number of jumps", "jumps", "whole", 1, 50),
            ("distance", "Best jump height", "inches", "decimal", 1, 60),
        ],
        "record": "running_vertical_jump",
    },
    "Pogos": {
        "category": "jump",
        "max_boost": 2,
        "measure": lambda v: v["reps"],
        "range": (10, 40),
        "volume": lambda v: v["sets"] * v["reps"] / 150,
        "fields": [
            ("sets", "Sets", "sets", "whole", 1, 20),
            ("reps", "Contacts per set", "contacts", "whole", 1, 200),
        ],
    },
    # STAMINA
    "Interval Runs": {
        "category": "stamina",
        "max_boost": 4,
        # Seconds per mile: 4:00 pace is elite, 10:00 is a jog
        "measure": lambda v: v["time"] / v["distance"] * METERS_PER_MILE,
        "range": (240, 600, True),
        "volume": lambda v: v["sets"] * v["distance"] / 3200,
        "fields": [
            ("sets", "Number of intervals", "intervals", "whole", 1, 50),
            ("distance", "Distance of each interval", "meters", "decimal", 50, 5000),
            ("time", "Average time per interval", "seconds", "minutes", 5, 1800),
        ],
    },
    # INJURY
    "Sauna": {
        "category": "injury",
        "max_boost": 2,
        "measure": lambda v: v["time"],
        "range": (5, 20),
        "volume": lambda v: 1,
        "fields": [
            # Capped at 45 minutes because longer sessions are unsafe
            ("time", "Minutes in the sauna", "minutes", "whole", 1, 45),
        ],
    },
    "Normatec": {
        "category": "injury",
        "max_boost": 2,
        "measure": lambda v: v["time"],
        "range": (10, 30),
        "volume": lambda v: 1,
        "fields": [
            ("time", "Minutes in Normatec boots", "minutes", "whole", 1, 120),
        ],
    },
}


def training_boost(exercise_name, values, body_weight, current_rating, earlier_today=0):
    """Returns how many points one workout adds to its category's rating."""
    exercise = EXERCISES[exercise_name]

    measure = exercise["measure"](values)
    if exercise.get("per_body_weight"):
        measure = measure / body_weight if body_weight else 0

    performance = (calculate_rating(measure, *exercise["range"]) - 1) / 99
    quality = BASE_CREDIT + (1 - BASE_CREDIT) * performance
    volume = max(0, min(1, exercise["volume"](values)))
    freshness = 0.5 ** earlier_today
    headroom = max(0, 100 - current_rating) / 100

    return round(exercise["max_boost"] * quality * volume * freshness * headroom, 2)


def personal_record(exercise_name, values):
    """Returns (stat name, value) this workout measures, e.g. ("squat", 320.8), or None."""
    exercise = EXERCISES[exercise_name]
    if "record" not in exercise:
        return None
    return exercise["record"], round(exercise["measure"](values), 1)
