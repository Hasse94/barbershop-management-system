"""Tests for AppointmentRepository, against the real test database."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from barbershop.appointment import Appointment, AppointmentStatus
from barbershop.barber import Barber
from barbershop.customer import Customer
from barbershop.db_models import AppointmentRow
from barbershop.repositories import (
    AppointmentRepository,
    BarberRepository,
    CustomerRepository,
    ServiceRepository,
)
from barbershop.service import Service

START = datetime(2030, 1, 15, 10, 0, tzinfo=timezone.utc)


# ---------- Saved objects to book with ----------

@pytest.fixture
def customer(session):
    return CustomerRepository(session).add(Customer("Sara", "073 111 11 11", "sara@example.com"))


@pytest.fixture
def barber(session):
    return BarberRepository(session).add(Barber("Ali", "073 222 22 22"))


@pytest.fixture
def haircut(session):
    return ServiceRepository(session).add(Service("Haircut", Decimal("300"), 30))


@pytest.fixture
def beard_trim(session):
    return ServiceRepository(session).add(Service("Beard trim", Decimal("150"), 15))


# ---------- Tests ----------

def test_add_appointment_gives_it_an_id(session, customer, barber, haircut):
    appointment = AppointmentRepository(session).add(
        Appointment(customer, barber, [haircut], START)
    )

    assert appointment.id is not None


def test_end_time_is_stored(session, customer, barber, haircut, beard_trim):
    """The database needs it to refuse overlapping bookings."""
    saved = AppointmentRepository(session).add(
        Appointment(customer, barber, [haircut, beard_trim], START)
    )

    row = session.get(AppointmentRow, saved.id)
    assert row.end_time == START + timedelta(minutes=45)


def test_get_appointment_loads_everything(session, customer, barber, haircut, beard_trim):
    repo = AppointmentRepository(session)
    saved = repo.add(Appointment(customer, barber, [haircut, beard_trim], START))

    loaded = repo.get(saved.id)

    assert loaded.customer.email == "sara@example.com"
    assert loaded.barber.name == "Ali"
    assert [item.service.name for item in loaded.items] == ["Haircut", "Beard trim"]
    assert loaded.total_price == Decimal("450.00")
    assert loaded.start_time == START
    assert loaded.status is AppointmentStatus.SCHEDULED


def test_price_snapshot_survives_a_price_change(session, customer, barber, haircut):
    repo = AppointmentRepository(session)
    saved = repo.add(Appointment(customer, barber, [haircut], START))

    haircut.update_price(Decimal("400"))
    ServiceRepository(session).update(haircut)

    assert repo.get(saved.id).total_price == Decimal("300.00")


def test_update_saves_completion_and_tip(session, customer, barber, haircut):
    repo = AppointmentRepository(session)
    appointment = repo.add(Appointment(customer, barber, [haircut], START))

    appointment.complete(tip=Decimal("50"))
    repo.update(appointment)

    loaded = repo.get(appointment.id)
    assert loaded.status is AppointmentStatus.COMPLETED
    assert loaded.tip == Decimal("50.00")


def test_old_appointment_loads_after_barber_leaves(session, customer, barber, haircut):
    """restore() skips the booking rules, so history stays readable."""
    repo = AppointmentRepository(session)
    saved = repo.add(Appointment(customer, barber, [haircut], START))

    barber.deactivate()
    BarberRepository(session).update(barber)

    loaded = repo.get(saved.id)
    assert loaded is not None
    assert loaded.barber.is_active is False


def test_page_for_barber_is_ordered_by_time(session, customer, barber, haircut):
    omar = BarberRepository(session).add(Barber("Omar", "073 333 33 33"))
    repo = AppointmentRepository(session)
    later = repo.add(Appointment(customer, barber, [haircut], START + timedelta(hours=2)))
    earlier = repo.add(Appointment(customer, barber, [haircut], START))
    repo.add(Appointment(customer, omar, [haircut], START))  # Other barber: not included

    page, total = repo.list_page_for_barber(barber.id, limit=50, offset=0)

    assert [a.id for a in page] == [earlier.id, later.id]
    assert total == 2


@pytest.mark.parametrize(
    ("minutes", "overlaps"),
    [(-30, False), (-15, True), (0, True), (15, True), (30, False)],
)
def test_has_overlap(session, customer, barber, haircut, minutes, overlaps):
    """One booking 10:00–10:30, compared with another half hour around it."""
    repo = AppointmentRepository(session)
    repo.add(Appointment(customer, barber, [haircut], START))
    start = START + timedelta(minutes=minutes)

    assert repo.has_overlap(barber.id, start, start + timedelta(minutes=30)) is overlaps


def test_cancelled_appointment_does_not_overlap(session, customer, barber, haircut):
    repo = AppointmentRepository(session)
    appointment = repo.add(Appointment(customer, barber, [haircut], START))
    appointment.cancel()
    repo.update(appointment)

    assert not repo.has_overlap(barber.id, START, START + timedelta(minutes=30))


def test_list_scheduled_between_returns_only_that_period(session, customer, barber, haircut):
    repo = AppointmentRepository(session)
    inside = repo.add(Appointment(customer, barber, [haircut], START))
    cancelled = repo.add(Appointment(customer, barber, [haircut], START + timedelta(hours=1)))
    cancelled.cancel()
    repo.update(cancelled)
    repo.add(Appointment(customer, barber, [haircut], START + timedelta(days=7)))  # Next week

    found = repo.list_scheduled_between(barber.id, START, START + timedelta(days=1))

    assert [a.id for a in found] == [inside.id]


def test_unsaved_barber_cannot_be_booked(session, customer, haircut):
    unsaved = Barber("Omar", "073 333 33 33")

    with pytest.raises(ValueError):
        AppointmentRepository(session).add(Appointment(customer, unsaved, [haircut], START))


# ---------- The database rule against double booking ----------

def test_database_refuses_overlapping_appointments(session, customer, barber, haircut):
    """The repository doesn't check for overlaps itself: PostgreSQL does."""
    repo = AppointmentRepository(session)
    repo.add(Appointment(customer, barber, [haircut], START))  # 10:00–10:30

    with pytest.raises(IntegrityError):
        repo.add(Appointment(customer, barber, [haircut], START + timedelta(minutes=15)))


def test_database_allows_bookings_that_do_not_clash(session, customer, barber, haircut):
    omar = BarberRepository(session).add(Barber("Omar", "073 333 33 33"))
    repo = AppointmentRepository(session)
    first = repo.add(Appointment(customer, barber, [haircut], START))
    repo.add(Appointment(customer, omar, [haircut], START))  # Another barber
    repo.add(Appointment(customer, barber, [haircut], START + timedelta(minutes=30)))  # Right after

    first.cancel()
    repo.update(first)
    again = repo.add(Appointment(customer, barber, [haircut], START))  # The cancelled time

    assert again.id is not None
