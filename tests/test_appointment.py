"""Tests for Appointment, AppointmentItem and AppointmentStatus."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from barbershop.appointment import Appointment, AppointmentStatus
from barbershop.barber import Barber
from barbershop.customer import Customer
from barbershop.service import Service

START = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)


# ---------- Fixtures: ready-made objects that tests can ask for ----------

@pytest.fixture
def customer():
    return Customer("Sara", "073 111 11 11", "sara@example.com")


@pytest.fixture
def barber():
    return Barber("Ali", "073 222 22 22")


@pytest.fixture
def haircut():
    return Service("Haircut", Decimal("300"), 30)


@pytest.fixture
def beard_trim():
    return Service("Beard trim", Decimal("150"), 15)


@pytest.fixture
def appointment(customer, barber, haircut, beard_trim):
    """A scheduled appointment: haircut + beard trim, 10:00 to 10:45."""
    return Appointment(customer, barber, [haircut, beard_trim], START)


# ---------- Creating an appointment ----------

def test_new_appointment_is_scheduled(appointment):
    assert appointment.status is AppointmentStatus.SCHEDULED
    assert appointment.tip == Decimal("0")


def test_totals_are_calculated_from_services(appointment):
    assert appointment.total_price == Decimal("450")
    assert appointment.total_duration == 45


def test_end_time_is_start_plus_duration(appointment):
    assert appointment.end_time == START + timedelta(minutes=45)


def test_price_change_does_not_affect_booked_appointment(appointment, haircut):
    """The snapshot keeps the booking-time price."""
    haircut.update_price(Decimal("400"))

    assert appointment.total_price == Decimal("450")


def test_items_cannot_be_changed(appointment):
    with pytest.raises(AttributeError):
        appointment.items[0].price = Decimal("1")


# ---------- Validation ----------

def test_no_services_raises_error(customer, barber):
    with pytest.raises(ValueError):
        Appointment(customer, barber, [], START)


def test_inactive_barber_raises_error(customer, barber, haircut):
    barber.deactivate()

    with pytest.raises(ValueError):
        Appointment(customer, barber, [haircut], START)


def test_inactive_service_raises_error(customer, barber, haircut):
    haircut.deactivate()

    with pytest.raises(ValueError):
        Appointment(customer, barber, [haircut], START)


def test_start_time_without_timezone_raises_error(customer, barber, haircut):
    no_timezone = datetime(2026, 12, 3, 10, 0)

    with pytest.raises(ValueError):
        Appointment(customer, barber, [haircut], no_timezone)


# ---------- Status changes ----------

def test_complete_with_tip(appointment):
    appointment.complete(tip=Decimal("50"))

    assert appointment.status is AppointmentStatus.COMPLETED
    assert appointment.tip == Decimal("50")


def test_negative_tip_raises_error_and_keeps_status(appointment):
    with pytest.raises(ValueError):
        appointment.complete(tip=Decimal("-10"))

    assert appointment.status is AppointmentStatus.SCHEDULED


def test_cancel(appointment):
    appointment.cancel()

    assert appointment.status is AppointmentStatus.CANCELLED


def test_mark_no_show(appointment):
    appointment.mark_no_show()

    assert appointment.status is AppointmentStatus.NO_SHOW


@pytest.mark.parametrize("finish", ["complete", "cancel", "mark_no_show"])
def test_finished_appointment_cannot_change(appointment, finish):
    """Once an appointment reaches a final state, no status change is allowed."""
    getattr(appointment, finish)()

    for action in ["complete", "cancel", "mark_no_show"]:
        with pytest.raises(ValueError):
            getattr(appointment, action)()


# ---------- Overlap ----------

def test_overlapping_appointments(appointment, customer, barber, haircut):
    later = Appointment(customer, barber, [haircut], START + timedelta(minutes=30))

    assert appointment.overlaps_with(later)
    assert later.overlaps_with(appointment)


def test_back_to_back_appointments_do_not_overlap(appointment, customer, barber, haircut):
    next_one = Appointment(customer, barber, [haircut], START + timedelta(minutes=45))

    assert not appointment.overlaps_with(next_one)
