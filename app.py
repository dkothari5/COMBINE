"""
Main menu and feature functions for COMBINE.
Each function is a skeleton: fill in the TODO.
"""

from sqlalchemy import select

from database import init_db, session
from models import User, Stat, Exercise, ExerciseQuantity, Score, Challenge, Message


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
    else:
        user = login_menu()
    


    # TODO: login, then show stats, meta scores, leaderboard rank


if __name__ == "__main__":
    main()
