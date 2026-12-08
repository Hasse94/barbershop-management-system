"""Repositories: save and load domain objects.

Each repository converts between a domain class (the rules) and its table
row (the storage). The rest of the app never touches table rows or SQL.

Repositories call flush(), never commit(): changes are sent to the database
inside the current transaction, and the caller decides when to commit.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from barbershop.barber import Barber
from barbershop.customer import Customer
from barbershop.db_models import BarberRow, CustomerRow, ServiceRow
from barbershop.service import Service


class Repository:
    """Shared save/load logic for all simple repositories.

    Subclasses only say which table they use (row_class) and how to copy
    data between the domain object and the row. Everything else lives here.
    """

    row_class: type  # Each subclass sets this, e.g. BarberRow

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, obj):
        """Save a new object and give it its database id.

        Raises:
            ValueError: If the object is already saved.
        """
        if obj.id is not None:
            raise ValueError("This object is already saved.")
        row = self.row_class()
        self._copy_to_row(obj, row)
        self._session.add(row)
        self._session.flush()  # Sends the INSERT, so PostgreSQL assigns the id
        obj.id = row.id
        return obj

    def get(self, obj_id: int):
        """Load one object by id, or return None if it doesn't exist."""
        row = self._session.get(self.row_class, obj_id)
        return None if row is None else self._to_domain(row)

    def list_all(self) -> list:
        """Load every object, oldest first."""
        rows = self._session.scalars(select(self.row_class).order_by(self.row_class.id))
        return [self._to_domain(row) for row in rows]

    def update(self, obj) -> None:
        """Save changes made to an object that was loaded or added earlier.

        Raises:
            LookupError: If the object was never saved.
        """
        row = None if obj.id is None else self._session.get(self.row_class, obj.id)
        if row is None:
            raise LookupError("Cannot update an object that is not saved.")
        self._copy_to_row(obj, row)
        self._session.flush()

    # ---------- Each subclass fills these in ----------

    def _copy_to_row(self, obj, row) -> None:
        raise NotImplementedError

    def _to_domain(self, row):
        raise NotImplementedError


class BarberRepository(Repository):
    row_class = BarberRow

    def _copy_to_row(self, barber: Barber, row: BarberRow) -> None:
        row.name = barber.name
        row.phone = barber.phone
        row.is_active = barber.is_active

    def _to_domain(self, row: BarberRow) -> Barber:
        # Rebuild through the normal constructor, so the domain rules still apply.
        barber = Barber(row.name, row.phone)
        if not row.is_active:
            barber.deactivate()
        barber.id = row.id
        return barber


class CustomerRepository(Repository):
    row_class = CustomerRow

    def _copy_to_row(self, customer: Customer, row: CustomerRow) -> None:
        row.name = customer.name
        row.phone = customer.phone
        row.email = customer.email

    def _to_domain(self, row: CustomerRow) -> Customer:
        customer = Customer(row.name, row.phone, row.email)
        customer.id = row.id
        return customer


class ServiceRepository(Repository):
    row_class = ServiceRow

    def _copy_to_row(self, service: Service, row: ServiceRow) -> None:
        row.name = service.name
        row.price = service.price
        row.duration_minutes = service.duration_minutes
        row.is_active = service.is_active

    def _to_domain(self, row: ServiceRow) -> Service:
        service = Service(row.name, row.price, row.duration_minutes)
        if not row.is_active:
            service.deactivate()
        service.id = row.id
        return service