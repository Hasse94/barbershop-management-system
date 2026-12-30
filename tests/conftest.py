"""Shared fixtures for tests that need a real PostgreSQL database.

pytest loads conftest.py automatically, so every test file can use these
fixtures just by naming them as parameters.
"""
import itertools
import os
from datetime import datetime, time, timezone

import pytest
from dotenv import load_dotenv
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from barbershop.db_models import AppointmentRow, Base
from barbershop.repositories import ScheduleRepository, UserRepository
from barbershop.schedule import WorkingHours
from barbershop.security import create_access_token
from barbershop.users import Role, User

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
    with engine.begin() as connection:  # Needed by the rule against double booking
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS btree_gist"))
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




_account_numbers = itertools.count(1)  # Gives every test account its own email


@pytest.fixture
def login_as(session: Session):
    """Create an account in the test database and return its login header.

    Usage in a test:  headers = login_as("owner")
                      headers = login_as("barber", barber_id=ali_id)
    The account is saved directly, without the slow password hashing,
    and the token is made directly, without calling /auth/login.
    """

    def _login_as(
        role: str, barber_id: int | None = None, customer_id: int | None = None
    ) -> dict[str, str]:
        user = UserRepository(session).add(
            User(
                email=f"account{next(_account_numbers)}@example.com",
                password_hash="not-used-in-these-tests",
                role=Role(role),
                barber_id=barber_id,
                customer_id=customer_id,
            )
        )
        return {"Authorization": f"Bearer {create_access_token(user.id, user.role.value)}"}

    return _login_as


@pytest.fixture
def open_all_week(session: Session):
    """Give a barber working hours 08:00–20:00 every day.

    Usage in a test:  open_all_week(barber_id)
    For tests that are about booking, not about working hours.
    """

    def _open_all_week(barber_id: int) -> None:
        ScheduleRepository(session).replace_working_hours(
            barber_id, [WorkingHours(day, time(8), time(20)) for day in range(7)]
        )

    return _open_all_week


@pytest.fixture
def move_to_past(session: Session):
    """Pretend an appointment has already started, by moving it back in time.

    Usage in a test:  move_to_past(appointment_id)
    The API refuses bookings in the past, so tests book ahead and then move them.
    """

    def _move_to_past(appointment_id: int) -> None:
        row = session.get(AppointmentRow, appointment_id)
        length = row.end_time - row.start_time
        row.start_time = datetime(2020, 1, 15, 10, tzinfo=timezone.utc)
        row.end_time = row.start_time + length  # Keep the same length
        session.flush()

    return _move_to_past
