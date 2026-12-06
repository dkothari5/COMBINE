"""
Shared fixtures for all test files in this folder.
pytest finds this file automatically, so test files never import it.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

import app
from database import Base


@pytest.fixture
def engine():
    # A new, empty database in memory for each test. 
    # This ensures that the live database isn't touched
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine


@pytest.fixture
def db_session(engine, monkeypatch):
    #A session on the test database. app.py uses it too
    session = Session(engine)
    monkeypatch.setattr(app, "session", session)
    return session