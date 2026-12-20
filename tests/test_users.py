"""Tests for the User class rules."""

import pytest

from barbershop.users import Role, User


def test_email_is_cleaned():
    user = User(email=" Owner@Example.com ", password_hash="x", role=Role.OWNER)

    assert user.email == "owner@example.com"


def test_owner_cannot_be_linked_to_a_barber():
    with pytest.raises(ValueError):
        User(email="owner@example.com", password_hash="x", role=Role.OWNER, barber_id=1)


def test_barber_account_needs_a_barber():
    with pytest.raises(ValueError):
        User(email="ali@example.com", password_hash="x", role=Role.BARBER)
