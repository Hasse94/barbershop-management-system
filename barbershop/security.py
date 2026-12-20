"""Password hashing and access tokens.

Passwords are never stored, only their Argon2 hash. Tokens are signed with
JWT_SECRET, so nobody can change their contents without the server noticing.
"""

import os
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import jwt
from dotenv import load_dotenv
from pwdlib import PasswordHash

load_dotenv()

ACCESS_TOKEN_MINUTES = 30
ALGORITHM = "HS256"
MIN_PASSWORD_LENGTH = 8

_password_hash = PasswordHash.recommended()  # Argon2 with recommended settings


def hash_password(password: str) -> str:
    """Turn a password into a one-way hash. The password can't be recovered from it."""
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Check a typed password against a stored hash."""
    return _password_hash.verify(password, password_hash)


def validate_password(password: str) -> None:
    """Raise ValueError if the password is too short."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")


@lru_cache
def dummy_hash() -> str:
    """A hash of a random password, used to make failed logins take the same time."""
    return hash_password("not-a-real-password-only-for-timing")


def _secret() -> str:
    secret = os.getenv("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET is not set. Add it to .env.")
    return secret


def create_access_token(user_id: int, role: str, now: datetime | None = None) -> str:
    """Create a signed token holding only the user id, role and expiry time."""
    if now is None:
        now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),  # "subject": who the token is for
        "role": role,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),  # expiry time
    }
    return jwt.encode(payload, _secret(), algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Check a token's signature and expiry, and return its contents.

    Raises:
        jwt.InvalidTokenError: If the token is forged, damaged or expired.
    """
    return jwt.decode(token, _secret(), algorithms=[ALGORITHM])
