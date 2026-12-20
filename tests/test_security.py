"""Tests for password hashing and tokens."""

from datetime import datetime, timedelta, timezone

import jwt
import pytest

from barbershop.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_hash_is_not_the_password():
    assert hash_password("correct-horse") != "correct-horse"


def test_verify_password():
    stored = hash_password("correct-horse")

    assert verify_password("correct-horse", stored) is True
    assert verify_password("wrong-horse", stored) is False


def test_token_holds_user_id_and_role():
    payload = decode_access_token(create_access_token(5, "customer"))

    assert payload["sub"] == "5"
    assert payload["role"] == "customer"


def test_expired_token_is_rejected():
    an_hour_ago = datetime.now(timezone.utc) - timedelta(hours=1)
    token = create_access_token(5, "customer", now=an_hour_ago)

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_forged_token_is_rejected():
    """A token signed with another key, e.g. by an attacker who sets role=owner."""
    forged = jwt.encode(
        {"sub": "5", "role": "owner", "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
        "attacker-key-that-is-long-enough-to-avoid-warnings",
        algorithm="HS256",
    )

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(forged)
