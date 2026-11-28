"""Tests for the shared validation rules."""

import pytest

from barbershop.validators import validate_email, validate_name, validate_phone


# ---------- validate_name ----------

def test_validate_name_strips_spaces():
    assert validate_name("  Ali  ") == "Ali"


@pytest.mark.parametrize("bad_name", ["", "   "])
def test_validate_name_rejects_empty(bad_name):
    with pytest.raises(ValueError):
        validate_name(bad_name)


def test_validate_name_uses_field_in_message():
    """The error message names the field, e.g. 'Barber name cannot be empty.'"""
    with pytest.raises(ValueError, match="Barber name"):
        validate_name("", "Barber name")


# ---------- validate_phone ----------

@pytest.mark.parametrize(
    "raw, expected",
    [
        ("0731111111", "0731111111"),
        ("073 111 11 11", "0731111111"),
        ("073-111 11 11", "0731111111"),
        ("+46731111111", "+46731111111"),
    ],
)
def test_validate_phone_accepts_and_cleans(raw, expected):
    assert validate_phone(raw) == expected


@pytest.mark.parametrize("bad_phone", ["abc", "123", "", "+", "07311111111111111"])
def test_validate_phone_rejects_invalid(bad_phone):
    with pytest.raises(ValueError):
        validate_phone(bad_phone)

# ---------- validate_email ----------

def test_validate_email_cleans_and_lowercases():
    assert validate_email("  Sara@Example.com ") == "sara@example.com"


@pytest.mark.parametrize(
    "bad_email",
    ["", "sara", "sara@", "@example.com", "sara@example", "sara@@example.com",
     "sa ra@example.com", "sara@.com", "sara@example."],
)
def test_validate_email_rejects_invalid(bad_email):
    with pytest.raises(ValueError):
        validate_email(bad_email)