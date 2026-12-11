"""Tests for the Customer class."""

import pytest

from barbershop.customer import Customer


def make_customer() -> Customer:
    """Create a valid customer for tests that need one."""
    return Customer("Sara", "073 111 11 11", "sara@example.com")


def test_create_valid_customer():
    customer = Customer("  Sara  ", "073 111 11 11", " Sara@Example.com ")

    assert customer.name == "Sara"
    assert customer.phone == "0731111111"
    assert customer.email == "sara@example.com"


def test_empty_name_raises_error():
    with pytest.raises(ValueError, match="Customer name"):
        Customer("", "0731111111", "sara@example.com")


def test_contact_details_are_read_only():
    customer = make_customer()

    with pytest.raises(AttributeError):
        customer.email = "other@example.com"


def test_update_phone_only():
    customer = make_customer()

    customer.update_contact(phone="073 222 22 22")

    assert customer.phone == "0732222222"
    assert customer.email == "sara@example.com"  # Unchanged


def test_update_email_only():
    customer = make_customer()

    customer.update_contact(email="new@example.com")

    assert customer.email == "new@example.com"
    assert customer.phone == "0731111111"  # Unchanged


def test_invalid_update_changes_nothing():
    """If the email is invalid, the valid phone must not be saved either."""
    customer = make_customer()

    with pytest.raises(ValueError):
        customer.update_contact(phone="073 222 22 22", email="not-an-email")

    assert customer.phone == "0731111111"
    assert customer.email == "sara@example.com"
