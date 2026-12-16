"""Shared building blocks for the API, provided to endpoints through Depends()."""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session, sessionmaker

from barbershop.database import create_db_engine


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    """Create the session factory once, the first time a request needs it.

    Created lazily, so importing the app doesn't need a database
    (tests replace get_session with their own test session).
    """
    return sessionmaker(bind=create_db_engine())


def get_session() -> Iterator[Session]:
    """Give each request its own database session, closed afterwards.

    Endpoints that change data call session.commit() themselves. Anything
    not committed is thrown away when the session closes.
    """
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()


SessionDep = Annotated[Session, Depends(get_session)]
