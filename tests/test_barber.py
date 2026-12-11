"""Tests for the Barber class."""

import pytest

from barbershop.barber import Barber


def test_create_valid_barber():
    """A barber with valid data stores cleaned values and starts active."""
    barber = Barber("  Ali  ", "073 111 11 11")

    assert barber.name == "Ali"
    assert barber.phone == "0731111111"
    assert barber.is_active is True


def test_empty_name_raises_error():
    with pytest.raises(ValueError, match="Barber name"):
        Barber("", "0731111111")


def test_invalid_phone_raises_error():
    with pytest.raises(ValueError):
        Barber("Ali", "abc")


def test_is_active_is_read_only():
    barber = Barber("Ali", "0731111111")

    with pytest.raises(AttributeError):
        barber.is_active = False


def test_deactivate_and_activate():
    """A barber can leave and come back."""
    barber = Barber("Ali", "0731111111")

    barber.deactivate()
    assert barber.is_active is False

    barber.activate()
    assert barber.is_active is True
