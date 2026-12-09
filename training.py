"""
The exercise catalog and the training boost algorithm for Log Exercises.

Every logged workout earns a small boost to one category's rating:

    boost = max_boost * quality * volume * freshness * headroom

quality   - 0.4 just for doing the work, up to 1.0 for an elite performance
            (heavier weight, faster time, higher jump, ...)
volume    - 0 to 1: how much of a full session was done (sets, reps, distance)
freshness - 1 for the first time an exercise is logged today, then 0.5, 0.25, ...
            so logging the same workout over and over doesn't keep paying out
headroom  - (100 - current rating) / 100: the closer a rating is to 100,
            the smaller each gain, so a rating can never go over 100
"""

from ratings import calculate_rating


# The share of quality earned just for doing the exercise, before performance counts
BASE_CREDIT = 0.4

# 10 yards is 30 feet, so mph = 30 / seconds * 3600 / 5280 = 20.45 / seconds
FLYING_TEN_MPH = 20.4545

METERS_PER_MILE = 1609.34


def scale(value, minimum, maximum, reverse=False):
    """Turns a measurement into a score from 0 to 1 using the same ranges as ratings.py."""
    return (calculate_rating(value, minimum, maximum, reverse) - 1) / 99


def estimated_one_rep_max(weight, reps):
    """
    Estimates a 1 rep max with the Epley formula: weight * (1 + reps / 30).
    Sets of more than 10 reps are counted as 10 because the estimate gets unreliable.
    """
    if reps <= 1:
        return weight
    return weight * (1 + min(reps, 10) / 30)


# Each score function returns (performance, volume), both from 0 to 1.
# values is a dict of what the user entered, e.g. {"sets": 5, "reps": 5, "weight": 275}

# SPEED
def score_resisted_sprints(values, body_weight):
    # A heavier sled (relative to body weight) is harder work, up to 80% of body weight
    load = values["weight"] / body_weight if body_weight else 0
    # 200 total yards (e.g. 10 x 20 yards) is a full session
    return scale(load, 0.1, 0.8), values["sets"] * values["distance"] / 200


def score_flying_tens(values, body_weight):
    # The flying ten time converts to top speed, rated on the same 10-24 mph range
    mph = FLYING_TEN_MPH / values["time"]
    return scale(mph, 10, 24), values["sets"] / 6


def score_single_leg_bounds(values, body_weight):
    # Longer bounds are more powerful; 20 bounds per leg is a full session
    return scale(values["distance"], 4, 11), values["reps"] / 20


# AGILITY
def score_lateral_jumps(values, body_weight):
    # Jumps completed in 30 seconds; 4 rounds is a full session
    return scale(values["reps"], 20, 70), values["sets"] / 4


# STRENGTH
def score_lift(minimum_ratio, maximum_ratio):
    """Builds a score function for a barbell lift, rated on body weight ratios like ratings.py."""
    def score(values, body_weight):
        one_rep_max = estimated_one_rep_max(values["weight"], values["reps"])
        ratio = one_rep_max / body_weight if body_weight else 0
        # 25 total reps (5 x 5, 3 x 8, ...) is a full session
        return (scale(ratio, minimum_ratio, maximum_ratio),
                values["sets"] * values["reps"] / 25)
    return score


def score_pull_ups(values, body_weight):
    # Reps per set are rated on the same 0-30 range as the pull ups stat
    return scale(values["reps"], 0, 30), values["sets"] * values["reps"] / 40


# JUMP
def score_approach_jumps(values, body_weight):
    # Jump height is rated on the same 10-45 inch range as the running vertical
    return scale(values["distance"], 10, 45), values["reps"] / 12


def score_pogos(values, body_weight):
    # Longer unbroken sets build more ankle stiffness; 150 total contacts is a full session
    return scale(values["reps"], 10, 40), values["sets"] * values["reps"] / 150


# STAMINA
def score_interval_runs(values, body_weight):
    # Interval pace is converted to seconds per mile: 4:00 pace is elite, 10:00 is a jog
    pace = values["time"] / values["distance"] * METERS_PER_MILE
    # 3200 total meters (e.g. 8 x 400m) is a full session
    return (scale(pace, 240, 600, True),
            values["sets"] * values["distance"] / 3200)


# INJURY
def score_sauna(values, body_weight):
    # The benefits level off around 20 minutes; one session is a full session
    return scale(values["time"], 5, 20), 1


def score_normatec(values, body_weight):
    # The benefits level off around 30 minutes; one session is a full session
    return scale(values["time"], 10, 30), 1


# Every exercise a user can log.
# category  - the meta score category the exercise boosts
# max_boost - the most points one session can add to a rating of 0
# fields    - what the user is asked, as (column, label, unit, kind, lowest, highest)
#             column is where it is saved in ExerciseLog, kind works like STATS in app.py
# record    - the stat a logged performance can beat as a new personal record
EXERCISES = {
    "Resisted Sprints": {
        "category": "speed",
        "max_boost": 3,
        "score": score_resisted_sprints,
        "fields": [
            ("sets", "Number of sprints", "sprints", "whole", 1, 50),
            ("distance", "Distance of each sprint", "yards", "decimal", 5, 100),
            ("weight", "Sled weight", "lbs", "decimal", 1, 500),
        ],
    },
    "Flying Tens": {
        "category": "speed",
        "max_boost": 4,
        "score": score_flying_tens,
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
        "score": score_single_leg_bounds,
        "fields": [
            ("reps", "Bounds per leg", "bounds", "whole", 1, 100),
            ("distance", "Best bound distance", "feet", "decimal", 1, 20),
        ],
    },
    "Lateral Jumps": {
        "category": "agility",
        "max_boost": 4,
        "score": score_lateral_jumps,
        "fields": [
            ("sets", "Rounds of 30 seconds", "rounds", "whole", 1, 20),
            ("reps", "Best jumps in 30 seconds", "jumps", "whole", 1, 120),
        ],
    },
    "Squat": {
        "category": "strength",
        "max_boost": 4,
        "score": score_lift(0.5, 2.5),
        "fields": [
            ("sets", "Sets", "sets", "whole", 1, 20),
            ("reps", "Reps per set", "reps", "whole", 1, 50),
            ("weight", "Weight", "lbs", "decimal", 1, 1500),
        ],
        "record": "squat",
    },
    "Deadlift": {
        "category": "strength",
        "max_boost": 4,
        "score": score_lift(0.5, 3.0),
        "fields": [
            ("sets", "Sets", "sets", "whole", 1, 20),
            ("reps", "Reps per set", "reps", "whole", 1, 50),
            ("weight", "Weight", "lbs", "decimal", 1, 1500),
        ],
        "record": "deadlift",
    },
    "Bench Press": {
        "category": "strength",
        "max_boost": 4,
        "score": score_lift(0.25, 2.0),
        "fields": [
            ("sets", "Sets", "sets", "whole", 1, 20),
            ("reps", "Reps per set", "reps", "whole", 1, 50),
            ("weight", "Weight", "lbs", "decimal", 1, 1500),
        ],
        "record": "bench_press",
    },
    "Pull Ups": {
        "category": "strength",
        "max_boost": 4,
        "score": score_pull_ups,
        "fields": [
            ("sets", "Sets", "sets", "whole", 1, 20),
            ("reps", "Reps per set", "reps", "whole", 1, 100),
        ],
        "record": "pull_ups",
    },
    "Approach Jumps": {
        "category": "jump",
        "max_boost": 4,
        "score": score_approach_jumps,
        "fields": [
            ("reps", "Number of jumps", "jumps", "whole", 1, 50),
            ("distance", "Best jump height", "inches", "decimal", 1, 60),
        ],
        "record": "running_vertical_jump",
    },
    "Pogos": {
        "category": "jump",
        "max_boost": 2,
        "score": score_pogos,
        "fields": [
            ("sets", "Sets", "sets", "whole", 1, 20),
            ("reps", "Contacts per set", "contacts", "whole", 1, 200),
        ],
    },
    "Interval Runs": {
        "category": "stamina",
        "max_boost": 4,
        "score": score_interval_runs,
        "fields": [
            ("sets", "Number of intervals", "intervals", "whole", 1, 50),
            ("distance", "Distance of each interval", "meters", "decimal", 50, 5000),
            ("time", "Average time per interval", "seconds", "minutes", 5, 1800),
        ],
    },
    "Sauna": {
        "category": "injury",
        "max_boost": 2,
        "score": score_sauna,
        "fields": [
            # Capped at 45 minutes because longer sessions are unsafe
            ("time", "Minutes in the sauna", "minutes", "whole", 1, 45),
        ],
    },
    "Normatec": {
        "category": "injury",
        "max_boost": 2,
        "score": score_normatec,
        "fields": [
            ("time", "Minutes in Normatec boots", "minutes", "whole", 1, 120),
        ],
    },
}


def training_boost(exercise_name, values, body_weight, current_rating, earlier_today=0):
    """
    Returns how many points one workout adds to its category's rating.
    current_rating is the category rating before this workout and
    earlier_today is how many times this exercise was already logged today.
    """
    exercise = EXERCISES[exercise_name]
    performance, volume = exercise["score"](values, body_weight)

    # Doing more than a full session doesn't earn extra
    volume = max(0, min(1, volume))
    quality = BASE_CREDIT + (1 - BASE_CREDIT) * performance
    freshness = 0.5 ** earlier_today
    headroom = max(0, 100 - current_rating) / 100

    boost = exercise["max_boost"] * quality * volume * freshness * headroom
    return round(boost, 2)


def personal_record(exercise_name, values):
    """
    Returns (stat name, value) for the stat this workout measures, e.g.
    ("squat", 320.8) for an estimated 1 rep max, or None if it doesn't measure one.
    """
    stat_name = EXERCISES[exercise_name].get("record")
    if stat_name is None:
        return None

    if stat_name in ("squat", "deadlift", "bench_press"):
        value = estimated_one_rep_max(values["weight"], values["reps"])
    elif stat_name == "pull_ups":
        value = values["reps"]
    elif stat_name == "top_speed":
        value = FLYING_TEN_MPH / values["time"]
    else:
        value = values["distance"]

    return stat_name, round(value, 1)
