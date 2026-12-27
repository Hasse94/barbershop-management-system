"""Tests for the database table models (no database connection needed)."""

from barbershop.appointment import AppointmentStatus
from barbershop.db_models import Base


def test_all_tables_are_defined():
    assert set(Base.metadata.tables) == {
        "barbers",
        "customers",
        "users",
        "services",
        "appointments",
        "appointment_items",
        "working_hours",
        "time_off",
    }


def test_status_rule_allows_every_domain_status():
    """The database CHECK rule must include every status the domain can use."""
    appointments = Base.metadata.tables["appointments"]
    status_rule = next(
        constraint for constraint in appointments.constraints
        if constraint.name == "ck_appointments_status_valid"
    )
    for status in AppointmentStatus:
        assert f"'{status.value}'" in str(status_rule.sqltext)


def test_customer_email_is_unique():
    assert Base.metadata.tables["customers"].c.email.unique is True
