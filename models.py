"""
The file that holds the schema/classes
that will be used to create objects
and connect to data tables.
"""

from datetime import datetime

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    password: Mapped[str]
    age: Mapped[int | None]
    sex: Mapped[str | None]
    is_public: Mapped[bool] = mapped_column(default=True)


class Stat(Base):
    """One measurement a user entered, e.g. ("40_yard_dash", 4.6)."""
    __tablename__ = "stats"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    name: Mapped[str]
    category: Mapped[str]
    value: Mapped[float]


class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    category: Mapped[str]


class ExerciseQuantity(Base):
    """How many reps a user does of an exercise."""
    __tablename__ = "exercise_quantities"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id"), primary_key=True)
    reps: Mapped[int]


class ExerciseLog(Base):
    """
    One workout a user logged, e.g. 5 sets of 5 squats at 275 lbs.
    The value columns are general slots: each exercise in training.py
    says which ones it uses and what unit they are in.
    """
    __tablename__ = "exercise_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    exercise_id: Mapped[int] = mapped_column(ForeignKey("exercises.id"))
    sets: Mapped[int | None]
    reps: Mapped[int | None]
    weight: Mapped[float | None]
    distance: Mapped[float | None]
    time: Mapped[float | None]
    # How many points this workout added to its category's rating
    boost: Mapped[float] = mapped_column(default=0)
    logged_at: Mapped[datetime] = mapped_column(default=datetime.now)


class Score(Base):
    """A user's rating in one category."""
    __tablename__ = "scores"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    category: Mapped[str] = mapped_column(primary_key=True)
    rating: Mapped[int]


class Challenge(Base):
    __tablename__ = "challenges"

    id: Mapped[int] = mapped_column(primary_key=True)
    challenger_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    opponent_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    exercise: Mapped[str]
    winner_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    receiver_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    text: Mapped[str]
