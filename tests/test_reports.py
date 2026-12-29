"""Tests for the earnings query, against the real test database."""

from datetime import date, datetime
from decimal import Decimal

import pytest

from barbershop.appointment import Appointment
from barbershop.barber import Barber
from barbershop.customer import Customer
from barbershop.reports import ReportRepository, check_period
from barbershop.repositories import (
    AppointmentRepository,
    BarberRepository,
    CustomerRepository,
    ServiceRepository,
)
from barbershop.schedule import SHOP_TIMEZONE
from barbershop.service import Service

JANUARY = (date(2030, 1, 1), date(2030, 1, 31))


@pytest.fixture
def shop(session):
    """A customer, two barbers and two services."""
    customers, barbers, services = (
        CustomerRepository(session),
        BarberRepository(session),
        ServiceRepository(session),
    )
    return {
        "sara": customers.add(Customer("Sara", "073 111 11 11", "sara@example.com")),
        "ali": barbers.add(Barber("Ali", "073 222 22 22")),
        "omar": barbers.add(Barber("Omar", "073 333 33 33")),
        "haircut": services.add(Service("Haircut", Decimal("300"), 30)),
        "beard": services.add(Service("Beard trim", Decimal("150"), 15)),
    }


def visit(session, shop, when, services=("haircut",), tip=None):
    """Save an appointment with Ali. It is completed if a tip is given."""
    repository = AppointmentRepository(session)
    start = datetime.fromisoformat(when).replace(tzinfo=SHOP_TIMEZONE)
    appointment = repository.add(
        Appointment(shop["sara"], shop["ali"], [shop[name] for name in services], start)
    )
    if tip is not None:
        appointment.complete(Decimal(tip))
        repository.update(appointment)


def test_tip_is_counted_once_even_with_two_services(session, shop):
    visit(session, shop, "2030-01-15 10:00", services=("haircut", "beard"), tip="50")

    ali = ReportRepository(session).earnings(*JANUARY, barber_id=shop["ali"].id)[0]

    assert ali.completed_appointments == 1
    assert ali.service_revenue == Decimal("450.00")
    assert ali.tips == Decimal("50.00")
    assert ali.total == Decimal("500.00")


def test_only_completed_appointments_count(session, shop):
    visit(session, shop, "2030-01-15 10:00", tip="0")
    visit(session, shop, "2030-01-16 10:00")  # Still only scheduled

    ali = ReportRepository(session).earnings(*JANUARY)[0]

    assert ali.completed_appointments == 1
    assert ali.service_revenue == Decimal("300.00")


def test_period_follows_stockholm_days(session, shop):
    visit(session, shop, "2030-01-31 23:30", tip="10")  # Last evening of January
    visit(session, shop, "2030-02-01 00:30", tip="20")  # February in Stockholm, January in UTC

    ali = ReportRepository(session).earnings(*JANUARY)[0]

    assert ali.tips == Decimal("10.00")


def test_barber_who_earned_nothing_is_listed_with_zero(session, shop):
    report = ReportRepository(session).earnings(*JANUARY)

    assert [(row.name, row.completed_appointments, row.total) for row in report] == [
        ("Ali", 0, Decimal("0.00")),
        ("Omar", 0, Decimal("0.00")),
    ]


@pytest.mark.parametrize(
    "first_day, last_day",
    [
        (date(2030, 2, 1), date(2030, 1, 1)),  # Ends before it starts
        (date(2030, 1, 1), date(2031, 1, 2)),  # 367 days
    ],
)
def test_bad_period_is_refused(first_day, last_day):
    with pytest.raises(ValueError):
        check_period(first_day, last_day)


def test_a_whole_leap_year_is_allowed():
    check_period(date(2032, 1, 1), date(2032, 12, 31))  # 366 days
