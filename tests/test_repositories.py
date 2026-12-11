"""Tests for the repositories, against the real test database."""

from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from barbershop.barber import Barber
from barbershop.customer import Customer
from barbershop.db_models import ServiceRow
from barbershop.repositories import BarberRepository, CustomerRepository, ServiceRepository
from barbershop.service import Service

# ---------- Barbers ----------

def test_add_barber_gives_it_an_id(session):
    barber = BarberRepository(session).add(Barber("Ali", "073 222 22 22"))

    assert barber.id is not None


def test_get_barber_loads_saved_data(session):
    repo = BarberRepository(session)
    saved = repo.add(Barber("Ali", "073 222 22 22"))

    loaded = repo.get(saved.id)

    assert loaded.name == "Ali"
    assert loaded.phone == "0732222222"
    assert loaded.is_active is True


def test_get_unknown_barber_returns_none(session):
    assert BarberRepository(session).get(999) is None


def test_list_all_barbers_oldest_first(session):
    repo = BarberRepository(session)
    repo.add(Barber("Ali", "073 222 22 22"))
    repo.add(Barber("Omar", "073 333 33 33"))

    assert [b.name for b in repo.list_all()] == ["Ali", "Omar"]


def test_update_saves_deactivation(session):
    repo = BarberRepository(session)
    barber = repo.add(Barber("Ali", "073 222 22 22"))

    barber.deactivate()
    repo.update(barber)

    assert repo.get(barber.id).is_active is False


def test_adding_the_same_barber_twice_raises_error(session):
    repo = BarberRepository(session)
    barber = repo.add(Barber("Ali", "073 222 22 22"))

    with pytest.raises(ValueError):
        repo.add(barber)


def test_updating_unsaved_barber_raises_error(session):
    with pytest.raises(LookupError):
        BarberRepository(session).update(Barber("Ali", "073 222 22 22"))


# ---------- Customers ----------

def test_add_and_get_customer(session):
    repo = CustomerRepository(session)
    saved = repo.add(Customer("Sara", "073 111 11 11", "sara@example.com"))

    loaded = repo.get(saved.id)

    assert loaded.email == "sara@example.com"


def test_duplicate_email_is_blocked_by_the_database(session):
    """The UNIQUE rule lives in PostgreSQL, not in Python."""
    repo = CustomerRepository(session)
    repo.add(Customer("Sara", "073 111 11 11", "sara@example.com"))

    with pytest.raises(IntegrityError):
        repo.add(Customer("Other Sara", "073 444 44 44", "sara@example.com"))


# ---------- Services ----------

def test_service_price_comes_back_as_decimal(session):
    repo = ServiceRepository(session)
    saved = repo.add(Service("Haircut", Decimal("300"), 30))

    loaded = repo.get(saved.id)

    assert loaded.price == Decimal("300.00")
    assert isinstance(loaded.price, Decimal)


def test_update_saves_new_price(session):
    repo = ServiceRepository(session)
    service = repo.add(Service("Haircut", Decimal("300"), 30))

    service.update_price(Decimal("350"))
    repo.update(service)

    assert repo.get(service.id).price == Decimal("350.00")


def test_database_blocks_negative_price_even_without_python(session):
    """Second layer of protection: the CHECK rule in PostgreSQL itself."""
    session.add(ServiceRow(name="Broken", price=Decimal("-1"), duration_minutes=30))

    with pytest.raises(IntegrityError):
        session.flush()
