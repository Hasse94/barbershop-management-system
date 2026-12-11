"""Checks that the test database is set up correctly."""

from sqlalchemy import inspect, select

from barbershop.db_models import BarberRow


def test_all_tables_exist(session):
    table_names = set(inspect(session.connection()).get_table_names())

    assert {"barbers", "customers", "services", "appointments", "appointment_items"} <= table_names


def test_saved_row_gets_an_id(session):
    row = BarberRow(name="Ali", phone="0732222222")
    session.add(row)
    session.flush()  # Send to the database now, so PostgreSQL assigns the id

    assert row.id is not None


def test_each_test_starts_empty(session):
    """The row from the previous test was rolled back."""
    assert session.scalars(select(BarberRow)).all() == []
