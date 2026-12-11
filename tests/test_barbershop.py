"""Tests for BarberShop and Earnings."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from barbershop.appointment import AppointmentStatus
from barbershop.barber import Barber
from barbershop.barbershop import BarberShop
from barbershop.customer import Customer
from barbershop.service import Service

# A fixed "now", so tests never depend on the real clock.
NOW = datetime(2026, 12, 3, 9, 0, tzinfo=timezone.utc)
START = datetime(2026, 12, 3, 10, 0, tzinfo=timezone.utc)
DAY_START = datetime(2026, 12, 3, 0, 0, tzinfo=timezone.utc)
DAY_END = DAY_START + timedelta(days=1)


# ---------- Fixtures ----------

@pytest.fixture
def barber():
    return Barber("Ali", "073 222 22 22")


@pytest.fixture
def customer():
    return Customer("Sara", "073 111 11 11", "sara@example.com")


@pytest.fixture
def haircut():
    return Service("Haircut", Decimal("300"), 30)


@pytest.fixture
def beard_trim():
    return Service("Beard trim", Decimal("150"), 15)


@pytest.fixture
def shop(barber, customer, haircut, beard_trim):
    """A shop with one barber, one customer and two services."""
    shop = BarberShop("Test Shop")
    shop.add_barber(barber)
    shop.register_customer(customer)
    shop.add_service(haircut)
    shop.add_service(beard_trim)
    return shop


def book(shop, customer, barber, services, start):
    """Book with the fixed NOW, so the 'not in the past' rule is predictable."""
    return shop.book_appointment(customer, barber, services, start, now=NOW)


# ---------- Setup and collections ----------

def test_empty_shop_name_raises_error():
    with pytest.raises(ValueError):
        BarberShop("")


def test_shop_contains_what_was_added(shop, barber, customer, haircut):
    assert barber in shop.barbers
    assert customer in shop.customers
    assert haircut in shop.services


def test_adding_same_barber_twice_raises_error(shop, barber):
    with pytest.raises(ValueError):
        shop.add_barber(barber)


def test_collections_are_read_only(shop):
    with pytest.raises(AttributeError):
        shop.barbers.append(Barber("Omar", "073 333 33 33"))


def test_remove_barber_deactivates_but_keeps_history(shop, barber):
    shop.remove_barber(barber)

    assert barber.is_active is False
    assert barber in shop.barbers  # Still there: soft delete


def test_remove_unknown_barber_raises_error(shop):
    with pytest.raises(ValueError):
        shop.remove_barber(Barber("Omar", "073 333 33 33"))


def test_remove_service_deactivates(shop, haircut):
    shop.remove_service(haircut)

    assert haircut.is_active is False


# ---------- Booking ----------

def test_book_appointment(shop, customer, barber, haircut):
    appointment = book(shop, customer, barber, [haircut], START)

    assert appointment in shop.appointments
    assert appointment.status is AppointmentStatus.SCHEDULED


def test_booking_in_the_past_raises_error(shop, customer, barber, haircut):
    with pytest.raises(ValueError, match="past"):
        book(shop, customer, barber, [haircut], NOW - timedelta(hours=1))


def test_booking_unregistered_customer_raises_error(shop, barber, haircut):
    stranger = Customer("Lina", "073 444 44 44", "lina@example.com")

    with pytest.raises(ValueError):
        book(shop, stranger, barber, [haircut], START)


def test_booking_service_not_in_catalogue_raises_error(shop, customer, barber):
    unknown = Service("Hair colouring", Decimal("600"), 60)

    with pytest.raises(ValueError):
        book(shop, customer, barber, [unknown], START)


def test_double_booking_raises_error(shop, customer, barber, haircut):
    book(shop, customer, barber, [haircut], START)  # 10:00–10:30

    with pytest.raises(ValueError, match="already booked"):
        book(shop, customer, barber, [haircut], START + timedelta(minutes=15))


def test_back_to_back_booking_is_allowed(shop, customer, barber, haircut):
    book(shop, customer, barber, [haircut], START)  # 10:00–10:30
    book(shop, customer, barber, [haircut], START + timedelta(minutes=30))

    assert len(shop.appointments) == 2


def test_other_barber_can_take_the_same_time(shop, customer, barber, haircut):
    omar = shop.add_barber(Barber("Omar", "073 333 33 33"))
    book(shop, customer, barber, [haircut], START)
    book(shop, customer, omar, [haircut], START)

    assert len(shop.appointments) == 2


def test_cancelled_slot_can_be_booked_again(shop, customer, barber, haircut):
    first = book(shop, customer, barber, [haircut], START)
    first.cancel()

    book(shop, customer, barber, [haircut], START)

    assert len(shop.appointments) == 2


# ---------- Tracking ----------

def test_get_appointments_by_status(shop, customer, barber, haircut):
    done = book(shop, customer, barber, [haircut], START)
    cancelled = book(shop, customer, barber, [haircut], START + timedelta(hours=1))
    done.complete()
    cancelled.cancel()

    assert shop.get_appointments(status=AppointmentStatus.COMPLETED) == [done]
    assert shop.get_appointments(status=AppointmentStatus.CANCELLED) == [cancelled]


# ---------- Earnings ----------

def test_earnings_count_only_completed_appointments(shop, customer, barber, haircut, beard_trim):
    first = book(shop, customer, barber, [haircut, beard_trim], START)            # 450
    second = book(shop, customer, barber, [haircut], START + timedelta(hours=1))  # 300
    cancelled = book(shop, customer, barber, [haircut], START + timedelta(hours=2))
    book(shop, customer, barber, [haircut], START + timedelta(hours=3))  # Still scheduled

    first.complete(tip=Decimal("50"))
    second.complete()
    cancelled.cancel()

    earnings = shop.calculate_earnings(barber, DAY_START, DAY_END)

    assert earnings.service_revenue == Decimal("750")
    assert earnings.tips == Decimal("50")
    assert earnings.total == Decimal("800")


def test_earnings_only_include_the_period(shop, customer, barber, haircut):
    appointment = book(shop, customer, barber, [haircut], START)
    appointment.complete()

    next_day = shop.calculate_earnings(barber, DAY_END, DAY_END + timedelta(days=1))

    assert next_day.total == Decimal("0")


def test_earnings_period_must_be_valid(shop, barber):
    with pytest.raises(ValueError):
        shop.calculate_earnings(barber, DAY_END, DAY_START)
