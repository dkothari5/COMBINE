"""
Main menu and feature functions for COMBINE.
Each function is a skeleton: fill in the TODO.
"""

from sqlalchemy import select

from database import init_db, session
from models import User, Stat, Exercise, ExerciseQuantity, Score, Challenge, Message


# 1. Create account (Fletcher)
def create_account():
    # Checks that the username isn't already in the database
    username = input("Username: ")
    if session.scalar(select(User).where(User.username == username)):
        print("That username is already taken!")
        return None
    # Ensures that the password is at least 5 characters
    password1 = input("Password (At least 5 characters): ")
    while len(password1) < 5:
        password1 = input("Password (At least 5 characters): ")
    # Ensures that the passwords match
    password2 = input("Retype your password: ")
    if password1 != password2:
        print("Passwords do not match!")
        return None
    else: 
        # Once the user meets all the create account requirements, their account is added to the database
        user = User(username=username, password=password1)
        # Saves the user to the database
        session.add(user)
        session.commit()
        return user


# 2. Login (Dylan)
def login(username, password):
    """Return the User if username/password match, else None."""
    pass


# 3. Enter stats (Fletcher)
def enter_stat(user, name, value):
    """Save one Stat (e.g. "bench_press", 225) for the user."""
    pass


# 4. Log exercises (Dylan)
def log_exercise(user, exercise, times_per_week):
    """Create or update the user's ExerciseLog for this exercise."""
    pass


# 5. View meta scores (Fletcher)
def get_meta_scores(user):
    """Return a dict like {"speed": 80, "strength": 65, ..., "meta": 72} (1-100)."""
    pass


# 6. View leaderboards (Dylan)
def get_leaderboard(category="meta"):
    """Return public users sorted by their score in this category."""
    pass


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
    init_db()
    print("Welcome to Combine!")

    # Creates an account for a user
    user = create_account()
    if user is None:
        return
    print(f"Account created for {user.username}!")

    # TODO: login, then show stats, meta scores, leaderboard rank


if __name__ == "__main__":
    main()
