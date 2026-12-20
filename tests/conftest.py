"""Shared fixtures for tests that need a real PostgreSQL database.

pytest loads conftest.py automatically, so every test file can use these
fixtures just by naming them as parameters.
"""

import os

import pytest
from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from barbershop.db_models import Base

load_dotenv()

# Tests use their own secret, so they never depend on the real .env key.
os.environ.setdefault("JWT_SECRET", "test-secret-only-for-tests-not-for-production-use")


@pytest.fixture(scope="session")
def engine() -> Engine:
    """One engine for the whole test run, with fresh tables.

    scope="session": created once, not once per test, because building
    tables is slow compared to a single test.
    """
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set, skipping database tests.")

    engine = create_engine(url)
    Base.metadata.drop_all(engine)    # Start from a clean slate
    Base.metadata.create_all(engine)  # Build all tables from the models
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Session:
    """A database session for one test, rolled back afterwards.

    Everything the test saves happens inside a transaction that is never
    committed, so each test starts with empty tables and leaves nothing behind.
    """
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")

    yield session

    session.close()
    transaction.rollback()  # Undo everything the test did
    connection.close()


@pytest.fixture
def client(session: Session):
    """An HTTP test client whose requests use the rolled-back test session."""
    from fastapi.testclient import TestClient

    from barbershop.api.dependencies import get_session
    from barbershop.api.main import app

    app.dependency_overrides[get_session] = lambda: session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
