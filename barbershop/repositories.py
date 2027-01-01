"""Repositories: save and load domain objects.

Each repository converts between a domain class (the rules) and its table
row (the storage). The rest of the app never touches table rows or SQL.

Repositories call flush(), never commit(): changes are sent to the database
inside the current transaction, and the caller decides when to commit.
"""

from datetime import date, datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from barbershop.appointment import Appointment, AppointmentItem, AppointmentStatus
from barbershop.barber import Barber
from barbershop.customer import Customer
from barbershop.db_models import (
    AppointmentItemRow,
    AppointmentRow,
    BarberRow,
    CustomerRow,
    ServiceRow,
    TimeOffRow,
    UserRow,
    WorkingHoursRow,
)
from barbershop.schedule import WeeklySchedule, WorkingHours
from barbershop.service import Service
from barbershop.users import Role, User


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

    def list_page(self, limit: int, offset: int) -> tuple[list, int]:
        """Load one page, oldest first, and count everything.

        Returns:
            The objects on this page, and how many there are in total.
        """
        total = self._session.scalar(select(func.count()).select_from(self.row_class))
        rows = self._session.scalars(
            select(self.row_class).order_by(self.row_class.id).limit(limit).offset(offset)
        )
        return [self._to_domain(row) for row in rows], total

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


class AppointmentRepository:
    """Saves and loads appointments together with their items.

    Appointments point to a customer, a barber and services, and they own
    their items. So instead of inheriting from Repository, this class uses
    the other repositories (composition).
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._customers = CustomerRepository(session)
        self._barbers = BarberRepository(session)
        self._services = ServiceRepository(session)

    def add(self, appointment: Appointment) -> Appointment:
        """Save a new appointment and its items.

        Raises:
            ValueError: If the appointment is already saved, or if its
                customer, barber or services are not saved yet.
        """
        if appointment.id is not None:
            raise ValueError("This appointment is already saved.")
        services = [item.service for item in appointment.items]
        if any(obj.id is None for obj in [appointment.customer, appointment.barber, *services]):
            raise ValueError("Save the customer, barber and services before the appointment.")

        row = AppointmentRow(
            customer_id=appointment.customer.id,
            barber_id=appointment.barber.id,
            start_time=appointment.start_time,
            end_time=appointment.end_time,
            status=appointment.status.value,
            tip=appointment.tip,
            items=[
                AppointmentItemRow(
                    service_id=item.service.id,
                    price=item.price,  # The snapshot, not the service's current price
                    duration_minutes=item.duration_minutes,
                )
                for item in appointment.items
            ],
        )
        self._session.add(row)  # Saving the appointment also saves its items
        self._session.flush()
        appointment.id = row.id
        return appointment

    def get(self, appointment_id: int) -> Appointment | None:
        """Load one appointment by id, or return None if it doesn't exist."""
        row = self._session.get(AppointmentRow, appointment_id)
        return None if row is None else self._to_domain(row)

    def list_page_for_barber(
        self,
        barber_id: int,
        limit: int,
        offset: int,
        status: AppointmentStatus | None = None,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> tuple[list[Appointment], int]:
        """One page of a barber's appointments, earliest first, and how many match.

        The database filters before it cuts the page. start is included, end is not.
        """
        conditions = [AppointmentRow.barber_id == barber_id]
        if status is not None:
            conditions.append(AppointmentRow.status == status.value)
        if start is not None:
            conditions.append(AppointmentRow.start_time >= start)
        if end is not None:
            conditions.append(AppointmentRow.start_time < end)

        total = self._session.scalar(
            select(func.count()).select_from(AppointmentRow).where(*conditions)
        )
        rows = self._session.scalars(
            select(AppointmentRow)
            .where(*conditions)
            .order_by(AppointmentRow.start_time, AppointmentRow.id)  # id settles ties
            .limit(limit)
            .offset(offset)
        )
        return [self._to_domain(row) for row in rows], total

    def has_overlap(self, barber_id: int, start: datetime, end: datetime) -> bool:
        """True if the barber has a scheduled appointment that overlaps this time.

        The database answers yes or no, so no appointments are loaded.
        Back-to-back is fine: one may start exactly when another ends.
        """
        overlapping = (
            select(AppointmentRow.id)
            .where(
                AppointmentRow.barber_id == barber_id,
                AppointmentRow.status == AppointmentStatus.SCHEDULED.value,
                AppointmentRow.start_time < end,
                AppointmentRow.end_time > start,
            )
            .exists()
        )
        return self._session.scalar(select(overlapping))

    def list_scheduled_between(
        self, barber_id: int, start: datetime, end: datetime
    ) -> list[Appointment]:
        """One barber's scheduled appointments that start in the period, earliest first.

        The period includes start but not end. Only that part of the calendar is
        loaded, not the barber's whole history.
        """
        rows = self._session.scalars(
            select(AppointmentRow)
            .where(
                AppointmentRow.barber_id == barber_id,
                AppointmentRow.status == AppointmentStatus.SCHEDULED.value,
                AppointmentRow.start_time >= start,
                AppointmentRow.start_time < end,
            )
            .order_by(AppointmentRow.start_time)
        )
        return [self._to_domain(row) for row in rows]

    def update(self, appointment: Appointment) -> None:
        """Save a status change and tip. Items never change after booking.

        Raises:
            LookupError: If the appointment was never saved.
        """
        row = None if appointment.id is None else self._session.get(AppointmentRow, appointment.id)
        if row is None:
            raise LookupError("Cannot update an appointment that is not saved.")
        row.status = appointment.status.value
        row.tip = appointment.tip
        self._session.flush()

    def _to_domain(self, row: AppointmentRow) -> Appointment:
        """Rebuild the appointment exactly as stored, using restore()."""
        items = tuple(
            AppointmentItem(
                service=self._services.get(item_row.service_id),
                price=item_row.price,
                duration_minutes=item_row.duration_minutes,
            )
            for item_row in sorted(row.items, key=lambda item: item.id)  # Keep booking order
        )
        return Appointment.restore(
            appointment_id=row.id,
            customer=self._customers.get(row.customer_id),
            barber=self._barbers.get(row.barber_id),
            items=items,
            start_time=row.start_time,
            status=AppointmentStatus(row.status),
            tip=row.tip,
        )


class UserRepository(Repository):
    row_class = UserRow

    def get_by_email(self, email: str) -> User | None:
        """Find an account by email (case-insensitive), or return None."""
        row = self._session.scalars(
            select(UserRow).where(UserRow.email == email.strip().lower())
        ).first()
        return None if row is None else self._to_domain(row)

    def _copy_to_row(self, user: User, row: UserRow) -> None:
        row.email = user.email
        row.password_hash = user.password_hash
        row.role = user.role.value
        row.barber_id = user.barber_id
        row.customer_id = user.customer_id
        row.is_active = user.is_active

    def _to_domain(self, row: UserRow) -> User:
        return User(
            email=row.email,
            password_hash=row.password_hash,
            role=Role(row.role),
            barber_id=row.barber_id,
            customer_id=row.customer_id,
            is_active=row.is_active,
            id=row.id,
        )


class ScheduleRepository:
    """Saves and loads barbers' working hours and days off.

    Not a Repository subclass: a schedule isn't one row, it is several rows
    from two tables (working_hours and time_off), loaded together.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, barber_id: int) -> WeeklySchedule:
        """Load a barber's schedule. A barber with no rows gets an empty one (never working)."""
        hours = self._session.scalars(
            select(WorkingHoursRow).where(WorkingHoursRow.barber_id == barber_id)
        )
        days_off = self._session.scalars(
            select(TimeOffRow.date).where(TimeOffRow.barber_id == barber_id)
        )
        return WeeklySchedule(
            [WorkingHours(row.weekday, row.start_time, row.end_time) for row in hours],
            list(days_off),
        )

    def replace_working_hours(self, barber_id: int, hours: list[WorkingHours]) -> None:
        """Replace the barber's whole week with new working hours.

        Raises:
            ValueError: If two shifts are for the same weekday.
        """
        WeeklySchedule(hours)  # Check the rules before deleting anything
        self._session.execute(delete(WorkingHoursRow).where(WorkingHoursRow.barber_id == barber_id))
        self._session.add_all(
            WorkingHoursRow(
                barber_id=barber_id,
                weekday=shift.weekday,
                start_time=shift.start_time,
                end_time=shift.end_time,
            )
            for shift in hours
        )
        self._session.flush()

    def add_time_off(self, barber_id: int, day: date) -> None:
        """Give the barber a day off.

        Raises:
            IntegrityError: If that date is already a day off (→ 409 in the API).
        """
        self._session.add(TimeOffRow(barber_id=barber_id, date=day))
        self._session.flush()

    def remove_time_off(self, barber_id: int, day: date) -> bool:
        """Remove a day off. Returns False if it wasn't there."""
        result = self._session.execute(
            delete(TimeOffRow).where(TimeOffRow.barber_id == barber_id, TimeOffRow.date == day)
        )
        return result.rowcount > 0
