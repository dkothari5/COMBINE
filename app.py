"""
Main menu and feature functions for COMBINE.
Each function is a skeleton: fill in the TODO.
"""

from datetime import datetime

from sqlalchemy import select, func

from database import init_db, session
from models import User, Stat, Exercise, ExerciseQuantity, Score, Challenge, Message
from ratings import (
    speed_rating,
    agility_rating,
    strength_rating,
    jump_rating,
    stamina_rating,
    injury_rating,
    overall_rating,
    WEIGHTS
)
from training import EXERCISES, training_boost, personal_record


# 1. Create account (Fletcher)
def create_account(username, password1):
    # Checks that the username isn't already in the database
    if session.scalar(select(User).where(User.username == username)):
        print("That username is already taken!")
        return None
    else:
        user = User(username=username, password=password1)
        # Saves the user to the database
        session.add(user)
        session.commit()
        print(f"Account created for {user.username}!")
        return user

def create_account_menu():
    # Gets a username and password
    username = input("Username: ")
    password1 = input("Password (At least 5 characters): ")
    # Checks that the password is longer than 5 and that they match
    while len(password1) < 5:
        password1 = input("Password (At least 5 characters): ")
    password2 = input("Retype your password: ")
    while (password1 != password2):
        password2 = input("Retype your password correctly: ")
    # Returns the user object
    return create_account(username, password1)
# 2. Login (Dylan)
def login(username, password):
    """Return the User if username/password match, else None."""
    user = session.scalar(
        select(User).where(
            User.username == username,
            User.password == password
        )
    )
    return user
# Allows user to login to their account using the menu
def login_menu():
    username = input("Username: ")
    password = input("Password: ")

    user = login(username, password)

    # Prompts the user to try again if login fails
    while user is None:
        print("Invalid username and/or password")
        username = input("Username: ")
        password = input("Password: ")
        user = login(username, password)

    print(f"Welcome, {user.username}!")
    return user

# 3. Enter stats (Fletcher)
# Every stat a user enters when they create an account.
# Each entry is (name, label, category, unit, kind).
# kind is "decimal" (e.g. 4.55), "whole" (a count, e.g. 12) or "minutes" (typed as M:SS).
STATS = [
    ("height", "Height", "body", "inches", "decimal"),
    ("body_weight", "Body weight", "body", "lbs", "decimal"),
    ("40_yard_dash", "40 yard dash", "speed", "seconds", "decimal"),
    ("top_speed", "Top speed", "speed", "mph", "decimal"),
    ("10_yard_dash", "10 yard dash", "speed", "seconds", "decimal"),
    ("5_10_5", "5-10-5 shuttle", "agility", "seconds", "decimal"),
    ("bench_press", "Bench press (1 rep max)", "strength", "lbs", "decimal"),
    ("pull_ups", "Pull ups (max reps)", "strength", "reps", "whole"),
    ("deadlift", "Deadlift (1 rep max)", "strength", "lbs", "decimal"),
    ("squat", "Squat (1 rep max)", "strength", "lbs", "decimal"),
    ("countermovement_jump", "Countermovement jump", "jump", "inches", "decimal"),
    ("running_vertical_jump", "Running vertical jump", "jump", "inches", "decimal"),
    ("mile_time", "Mile time", "stamina", "seconds", "minutes"),
    ("significant_injuries", "Total significant injuries", "injury", "injuries", "whole"),
]


def parse_stat_value(text, kind):
    """
    Turn what the user typed into a number, or return None if it isn't valid.
    "minutes" values are typed as M:SS (e.g. 6:30) and saved as total seconds.
    """

    text = text.strip()
    # Removes leading and trailing characters from a string and returns a new string
    try:
        if kind == "minutes":
            minutes, seconds = text.split(":")
            minutes, seconds = int(minutes), int(seconds)
            if minutes < 0 or not 0 <= seconds < 60:
                return None
            value = minutes * 60 + seconds
        elif kind == "whole":
            value = int(text)
        else:
            value = float(text)
    except ValueError:
        return None

    # Counts can be 0 (no injuries, no pull ups); times, speeds, weights and jumps can't
    if kind == "whole":
        return value if value >= 0 else None
    return value if value > 0 else None


def enter_stat(user, name, value):
    """Save one Stat (e.g. "bench_press", 225) for the user."""
    category = next(stat[2] for stat in STATS if stat[0] == name)
    # If the user already has this stat, update it instead of saving a duplicate
    stat = session.scalar(
        select(Stat).where(Stat.user_id == user.id, Stat.name == name)
    )
    if stat is None:
        stat = Stat(user_id=user.id, name=name, category=category, value=value)
        session.add(stat)
    else:
        stat.value = value

    session.commit()

    # Recalculates the user's ratings whenever a stat changes
    get_meta_scores(user)

    return stat


def enter_stats_menu(user):
    """Prompt the user for every stat in STATS and save each one."""
    print("Now enter your stats.")
    current_category = None
    # Splits each each stat into its name, label, stat category, unit, and number format
    for name, label, category, unit, kind in STATS:
        # Prints a header each time a new category starts
        if category != current_category:
            print(f"\n-- {category.capitalize()} --")
            current_category = category

        # Builds the prompt: times ask for M:SS, other stats show their unit (e.g. lbs)
        if kind == "minutes":
            prompt = f"{label} (M:SS): "
        else:
            prompt = f"{label} ({unit}): "

        value = parse_stat_value(input(prompt), kind)
        # Keeps asking until the value is valid
        while value is None:
            if kind == "minutes":
                print("Please enter a time like 6:30.")
            elif kind == "whole":
                print("Please enter a whole number of 0 or more.")
            else:
                print("Please enter a number greater than 0.")
            value = parse_stat_value(input(prompt), kind)

        enter_stat(user, name, value)
    print("\nYour stats have been saved!")

# This is a getter for when a user wants to see their stats 
def get_stats(user):
    """Return a dict of the user's stats, e.g. {"bench_press": 225.0, ...}."""
    stats = session.scalars(select(Stat).where(Stat.user_id == user.id)).all()
    # .all() returns all matching stat instances as a standard python list
    return {stat.name: stat.value for stat in stats}


def format_stat_value(value, unit, kind):
    """Turn a saved value into readable text, e.g. 390 -> "6:30", 225.0 -> "225 lbs"."""
    # The two different kinds of units are minutes with format :, and units with whole number format
    if kind == "minutes":
        # Divmod takes in two non-complex numbers and returns a tuple containing their quotient and remainder
        minutes, seconds = divmod(int(value), 60)
        return f"{minutes}:{seconds:02d}"
    if kind == "whole" or value == int(value):
        return f"{int(value)} {unit}"
    return f"{value} {unit}"


def view_stats_menu(user):
    """Print all of the user's stats, grouped by category."""
    stats = get_stats(user)
    print(f"\n{user.username}'s stats")
    current_category = None
    for name, label, category, unit, kind in STATS:
        # Prints a header each time a new category starts
        if category != current_category:
            print(f"\n-- {category.capitalize()} --")
            current_category = category

        if name in stats:
            print(f"{label}: {format_stat_value(stats[name], unit, kind)}")
        else:
            print(f"{label}: not entered")


# 4. Log exercises (Fletcher)
# The exercise catalog and the boost algorithm live in training.py
def get_exercise(name):
    """Return the Exercise row for this name, adding it to the table if it is missing."""
    exercise = session.scalar(select(Exercise).where(Exercise.name == name))
    if exercise is None:
        exercise = Exercise(name=name, category=EXERCISES[name]["category"])
        session.add(exercise)
        session.commit()
    return exercise


def seed_exercises():
    """Make sure every exercise in training.py is in the exercises table."""
    for name in EXERCISES:
        get_exercise(name)

# Keeps track of how many times a user has logged an exercise in a date
def logs_today(user, exercise):
    """Count how many times the user has already logged this exercise today."""
    midnight = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    return session.scalar(
        select(func.count(ExerciseQuantity.id)).where(
            ExerciseQuantity.user_id == user.id,
            ExerciseQuantity.exercise_id == exercise.id,
            ExerciseQuantity.logged_at >= midnight
        )
    )


def get_training_boosts(user):
    """Return the total points the user has earned from workouts in each category."""
    rows = session.execute(
        select(Exercise.category, func.sum(ExerciseQuantity.boost))
        .join(Exercise, ExerciseQuantity.exercise_id == Exercise.id)
        .where(ExerciseQuantity.user_id == user.id)
        .group_by(Exercise.category)
    ).all()
    return {category: total for category, total in rows}


def log_exercise(user, exercise_name, values):
    """
    Save one workout, boost its category's rating and update any new personal record.
    values is what the user entered, e.g. {"sets": 5, "reps": 5, "weight": 275}.
    Returns (log, records), where records is a list of (stat name, old value, new value).
    """
    # Gets the exercise and the user's stats
    exercise = get_exercise(exercise_name)
    stats = get_stats(user)

    # The boost depends on how good the user's rating already is,
    # so a category with no rating yet (missing stats) can't be boosted
    current_rating = get_meta_scores(user).get(exercise.category)
    if current_rating is None:
        boost = 0
    else:
        boost = training_boost(exercise_name, values, stats.get("body_weight"),
                               current_rating, logs_today(user, exercise))
    
    log = ExerciseQuantity(user_id=user.id, exercise_id=exercise.id, boost=boost, **values)
    session.add(log)
    session.commit()

    # If the workout beat the stat it measures (e.g. a heavier squat), it becomes the new stat
    records = []
    record = personal_record(exercise_name, values)
    # For the stats, where higher is better, like squat weight, it updates the record is the new value is higher than old
    if record is not None:
        stat_name, value = record
        old_value = stats.get(stat_name)
        if old_value is None or value > old_value:
            enter_stat(user, stat_name, value)
            records.append((stat_name, old_value, value))

    # Saves the boosted ratings
    get_meta_scores(user)

    return log, records


def parse_exercise_value(text, kind, lowest, highest):
    """Like parse_stat_value, but also rejects values outside a realistic range."""
    value = parse_stat_value(text, kind)
    if value is None or not lowest <= value <= highest:
        return None
    return value


def choose_exercise():
    """Print every exercise grouped by category and return the name the user picks."""
    names = list(EXERCISES)
    current_category = None
    for number, name in enumerate(names, start=1):
        # Prints a header each time a new category starts
        category = EXERCISES[name]["category"]
        if category != current_category:
            print(f"\n-- {category.capitalize()} --")
            current_category = category
        print(f"{number}. {name}")

    choice = input("Choose an exercise: ")
    # Keeps asking until the choice is one of the listed numbers
    while not (choice.isdigit() and 1 <= int(choice) <= len(names)):
        choice = input("Invalid option. Try again: ")
    return names[int(choice) - 1]


def log_exercise_menu(user):
    """Ask which exercise the user did and how it went, then show what it earned."""
    name = choose_exercise()
    exercise = get_exercise(name)
    category = exercise.category
    print(f"\nLogging {name}")

    values = {}
    for column, label, unit, kind, lowest, highest in EXERCISES[name]["fields"]:
        # Times ask for M:SS, other values show their unit
        if kind == "minutes":
            prompt = f"{label} (M:SS): "
        else:
            prompt = f"{label} ({unit}): "

        value = parse_exercise_value(input(prompt), kind, lowest, highest)
        # Keeps asking until the value is valid and realistic
        while value is None:
            if kind == "minutes":
                low = format_stat_value(lowest, unit, kind)
                high = format_stat_value(highest, unit, kind)
                print(f"Please enter a time like 1:15, between {low} and {high}.")
            elif kind == "whole":
                print(f"Please enter a whole number from {lowest} to {highest}.")
            else:
                print(f"Please enter a number from {lowest} to {highest}.")
            value = parse_exercise_value(input(prompt), kind, lowest, highest)
        values[column] = value

    earlier_today = logs_today(user, exercise)
    before = get_meta_scores(user)
    log, records = log_exercise(user, name, values)
    after = get_meta_scores(user)

    print(f"\n{name} logged!")
    if category not in before:
        print(f"Enter all of your {category} stats to start earning training boosts.")
    else:
        # A new personal record raises the stat itself, so the rating can jump by more
        extra = ", plus your new personal record" if records else ""
        print(f"{category.capitalize()}: {before[category]} -> {after[category]}/100 "
              f"(+{log.boost:.2f} training points{extra})")
        # .2f displays a number rounded to 2 decimal places
        if earlier_today > 0:
            print(f"You already logged {name} today, so this session counted for less.")
        if after[category] == 100:
            print(f"Your {category} rating is maxed out!")

    # Celebrates any new personal records
    for stat_name, old_value, new_value in records:
        label, unit, kind = next((stat[1], stat[3], stat[4]) for stat in STATS
                                 if stat[0] == stat_name)
        new_text = format_stat_value(new_value, unit, kind)
        if old_value is None:
            print(f"New personal record! {label}: {new_text}")
        else:
            old_text = format_stat_value(old_value, unit, kind)
            print(f"New personal record! {label}: {old_text} -> {new_text}")
        # Lifts with more than one rep only give an estimate of the 1 rep max
        if values.get("weight") and values.get("reps", 1) > 1 and EXERCISES[name].get("record"):
            print("(Estimated from your sets with the Epley formula.)")

    if "meta" in before and "meta" in after and after["meta"] != before["meta"]:
        print(f"Overall Rating: {before['meta']} -> {after['meta']}/100")


# 5. View meta scores (Fletcher)
def get_meta_scores(user):
    """Calculates and saves the user's athletic ratings."""

    # Retrieves all of the user's athletic measurements
    # using Fletcher's existing get_stats() function
    stats = get_stats(user)

    # Creates a dictionary to store the calculated ratings
    ratings = {}

    # SPEED
    # Checks that all three speed measurements have been entered
    if all(name in stats for name in [
        "40_yard_dash", "10_yard_dash", "top_speed"
    ]):
        ratings["speed"] = speed_rating(
            stats["40_yard_dash"],
            stats["10_yard_dash"],
            stats["top_speed"]
        )

    # AGILITY
    # Calculates agility using the 5-10-5 shuttle time
    if "5_10_5" in stats:
        ratings["agility"] = agility_rating(
            stats["5_10_5"]
        )

    # STRENGTH
    # Checks that all strength measurements and body weight exist
    if all(name in stats for name in [
        "deadlift", "pull_ups", "bench_press",
        "squat", "body_weight"
    ]) and stats["body_weight"] > 0:

        ratings["strength"] = strength_rating(
            stats["deadlift"],
            stats["pull_ups"],
            stats["bench_press"],
            stats["squat"],
            stats["body_weight"]
        )

    # JUMP
    # Checks that both jump measurements have been entered
    if all(name in stats for name in [
        "running_vertical_jump", "countermovement_jump"
    ]):
        ratings["jump"] = jump_rating(
            stats["running_vertical_jump"],
            stats["countermovement_jump"]
        )

    # STAMINA
    # Calculates stamina using the user's mile time
    if "mile_time" in stats:
        ratings["stamina"] = stamina_rating(
            stats["mile_time"]
        )

    # INJURY
    # Calculates the rating based on significant injury history
    if "significant_injuries" in stats:
        ratings["injury"] = injury_rating(
            stats["significant_injuries"]
        )

    # TRAINING BOOSTS
    # Adds the points earned from logged exercises, never going over 100
    boosts = get_training_boosts(user)
    for category in list(ratings):
        if category in boosts:
            ratings[category] = min(100, round(ratings[category] + boosts[category]))

    # OVERALL META SCORE
    # Only calculates the overall rating if all six category ratings exist
    if all(category in ratings for category in WEIGHTS):
        ratings["meta"] = overall_rating(
            ratings["speed"],
            ratings["agility"],
            ratings["strength"],
            ratings["jump"],
            ratings["stamina"],
            ratings["injury"]
        )

    # Retrieves any ratings that have already been saved for the user
    existing_scores = session.scalars(
        select(Score).where(Score.user_id == user.id)
    ).all()

    # Removes outdated ratings if their required measurements are missing
    for score in existing_scores:
        if score.category in WEIGHTS or score.category == "meta":
            if score.category not in ratings:
                session.delete(score)

    # Goes through each calculated rating
    for category, rating in ratings.items():

        # Checks whether the user already has a score for this category
        score = session.scalar(
            select(Score).where(
                Score.user_id == user.id,
                Score.category == category
            )
        )

        # Creates a new score if one does not already exist
        if score is None:
            score = Score(
                user_id=user.id,
                category=category,
                rating=rating
            )

            session.add(score)

        # Updates the existing score instead of creating a duplicate
        else:
            score.rating = rating

    # Permanently saves all ratings to the database
    session.commit()

    # Returns all of the calculated ratings
    return ratings
def view_meta_scores_menu(user):
    """Displays the user's athletic ratings."""

    # Calculates the user's ratings using their latest measurements
    ratings = get_meta_scores(user)
    boosts = get_training_boosts(user)

    print(f"\n{user.username}'s Meta Scores:")

    # Lists the categories in the order they should be displayed
    categories = [
        "speed",
        "agility",
        "strength",
        "jump",
        "stamina",
        "injury",
        "meta"
    ]

    # Goes through each rating category
    for category in categories:

        # Displays the overall rating with a more descriptive label
        if category == "meta":
            label = "Overall Rating"
        else:
            label = category.capitalize()

        # Displays the rating if the required stats have been entered
        if category in ratings:
            # Shows how much of the rating came from logged exercises
            if boosts.get(category, 0) > 0:
                print(f"{label}: {ratings[category]}/100 "
                      f"(+{boosts[category]:.1f} from training)")
            else:
                print(f"{label}: {ratings[category]}/100")

        # Tells the user if a rating cannot yet be calculated
        else:
            print(f"{label}: Not yet rated")


# 6. View leaderboards (Dylan)

# Includes every rating category and the overall meta score(Asterik returns all the weights for how the meta score is calculated)
LEADERBOARD_CATEGORIES = ["meta", *WEIGHTS]


def get_leaderboard(category="meta"):
    """Return a list of (rank, username, rating) tuples."""

    # Rejects categories that do not have a leaderboard
    if category not in LEADERBOARD_CATEGORIES:
        raise ValueError("Invalid leaderboard category")

    # Joins the users and scores tables to retrieve
    # each athlete's username and rating
    # Only includes athletes who have a score
    # for the selected category
    rows = session.execute(
        select(User.username, Score.rating)
        .join(Score, User.id == Score.user_id)
        .where(Score.category == category)
        .order_by(Score.rating.desc(), User.username.asc())
    ).all()

    leaderboard = []
    previous_rating = None
    rank = 0

    # Goes through each athlete in descending rating order(enumerate adds counter to this iteration)
    # enumerate starts at 1 instead of 0
    for position, (username, rating) in enumerate(rows, start=1):

        # Only changes the rank if the rating differs
        # from the previous athlete's rating
        if rating != previous_rating:
            rank = position

        # Adds the athlete's rank, username, and rating
        # as a tuple to the leaderboard
        leaderboard.append((rank, username, rating))

        # Stores the rating to check for ties
        # with the next athlete
        previous_rating = rating

    return leaderboard


def view_leaderboard_menu():
    """Allows users to choose and view a leaderboard."""

    while True:
        print("\n-- View Leaderboards --")

        # Displays a numbered option for each leaderboard
        for number, category in enumerate(
            LEADERBOARD_CATEGORIES, start=1
        ):
            if category == "meta":
                label = "Overall Meta Score"
            else:
                label = category.capitalize()

            print(f"{number}. {label}")

        print("0. Back to main menu")

        # Creates a list of valid menu choices
        valid_choices = [
            str(number) for number in
            range(len(LEADERBOARD_CATEGORIES) + 1)
        ]

        choice = input("Choose a leaderboard: ").strip()

        # Keeps asking until the user selects a valid option
        while choice not in valid_choices:
            choice = input("Invalid option. Try again: ").strip()

        # Returns the user to the main menu
        if choice == "0":
            return

        # Subtracts 1 because menu options start at 1
        # but list indexes start at 0
        category = LEADERBOARD_CATEGORIES[int(choice) - 1]

        # Retrieves the selected leaderboard
        leaderboard = get_leaderboard(category)

        if category == "meta":
            label = "Overall Meta Score"
        else:
            label = category.capitalize()

        print(f"\n-- {label} Leaderboard --")

        # Handles the case where no athletes have a rating
        if not leaderboard:
            print("No athletes have a rating in this category yet.")

        else:
            # Displays each athlete's rank, username, and rating
            for rank, username, rating in leaderboard:
                print(f"{rank}. {username}: {rating}/100")


# 8. Public/private accounts (Fletcher)
def set_public(user, is_public):
    """Turn leaderboard visibility on or off for the user."""
    pass


# 9. Leaderboard filtering (Dylan)
def filter_leaderboard(category="meta", min_age=None, max_age=None, sex=None):
    """Same as get_leaderboard but only users matching age/sex."""
    pass


# 10. Challenge system (Fletcher)
def create_challenge(challenger, opponent, exercise):
    """Create a Challenge between two users."""
    pass


def finish_challenge(challenge, winner):
    """Set the winner and swap/adjust ratings."""
    pass


# 11. DM (Dylan)
def send_message(sender, receiver, text):
    """Save a Message from sender to receiver."""
    pass


def get_messages(user):
    """Return all Messages sent to the user."""
    pass


# 12. View archetype (Fletcher)
def get_archetype(user):
    """Return a label like "Speedster" based on the user's best category."""
    pass


# 13. Suggestions (Dylan)
def get_suggestions(user):
    """Return a list of tips for the user's weakest categories."""
    pass


# Main menu
def main():
    # Imported here because seed.py imports from app.py
    from seed import seed
    # Creates the tables and fills in any missing sample data
    seed()
    print("Welcome to Combine!")
    # Menu Options
    print("1. Create Account")
    print("2. Login")

    choice = input("Choose an option: ")
    # Checks for invalid menu choice
    while choice != "1" and choice != "2":
        choice = input("Invalid option. Try again: ")
    
    if choice == "1":
        user = create_account_menu()
        while user is None:
            user = create_account_menu()
        # New users enter their stats right after creating their account
        enter_stats_menu(user)
    else:
        user = login_menu()

    # Menu for a logged-in user
    while True:
        print("\n1. View stats")
        print("2. View meta scores")
        print("3. Log exercise")
        print("4. View leaderboards")
        print("5. Quit")

        choice = input("Choose an option: ")

        # Keeps asking until the user enters a valid option
        while choice not in ["1", "2", "3", "4", "5"]:
            choice = input("Invalid option. Try again: ")

        # Displays the user's athletic measurements
        if choice == "1":
            view_stats_menu(user)

        # Displays the user's calculated athletic ratings
        elif choice == "2":
            view_meta_scores_menu(user)

        # Logs a workout and boosts the matching rating
        elif choice == "3":
            log_exercise_menu(user)

        # Displays the leaderboard menu
        elif choice == "4":
            view_leaderboard_menu()

        # Exits the application
        else:
            print("Goodbye!")
            break

    # TODO: meta scores, leaderboard rank


if __name__ == "__main__":
    main()
