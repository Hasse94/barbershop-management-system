"""Shared building blocks for the API, provided to endpoints through Depends()."""

from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session, sessionmaker

from barbershop.database import create_db_engine
from barbershop.repositories import UserRepository
from barbershop.security import decode_access_token
from barbershop.users import User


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

# Tells FastAPI (and the /docs Authorize button) where tokens come from.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], session: SessionDep) -> User:
    """Find the logged-in user from the request's token, or answer 401."""
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        user_id = int(decode_access_token(token)["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise unauthorized from None
    user = UserRepository(session).get(user_id)
    if user is None or not user.is_active:
        raise unauthorized
    return user


# Shortcut for endpoints: "this endpoint needs a logged-in user".
CurrentUserDep = Annotated[User, Depends(get_current_user)]

