"""Appointment model: a booking of one or more services with a barber."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from enum import Enum

from barbershop.barber import Barber
from barbershop.customer import Customer
from barbershop.service import Service


class AppointmentStatus(Enum):
    """The fixed set of states an appointment can be in."""

    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


@dataclass(frozen=True)
class AppointmentItem:
    """One service inside an appointment, with its price and duration at booking time.

    This is a snapshot: if the service's price changes later, the
    appointment keeps the price the customer was given when booking.
    frozen=True makes the item read-only after it is created.
    """

    service: Service
    price: Decimal
    duration_minutes: int

    @classmethod
    def from_service(cls, service: Service) -> "AppointmentItem":
        """Create a snapshot of the service's current price and duration."""
        return cls(
            service=service,
            price=service.price,
            duration_minutes=service.duration_minutes,
        )


class Appointment:
    """A customer's booking with a barber for one or more services.

    The status can only change through complete(), cancel() and
    mark_no_show(), and only while the appointment is still scheduled.
    """

    def __init__(
        self,
        customer: Customer,
        barber: Barber,
        services: list[Service],
        start_time: datetime,
    ) -> None:
        """Create a scheduled appointment after checking that the booking is valid.

        Args:
            customer: The customer who books.
            barber: The barber who does the work. Must be active.
            services: One or more services. All must be active.
            start_time: When the appointment starts. Must include a time zone.

        Raises:
            ValueError: If there are no services, the barber or a service
                is inactive, or the start time has no time zone.
        """
        # Validate the whole booking before storing anything.
        if not services:
            raise ValueError("An appointment needs at least one service.")
        if not barber.is_active:
            raise ValueError("Cannot book an inactive barber.")
        if any(not service.is_active for service in services):
            raise ValueError("Cannot book an inactive service.")
        if start_time.tzinfo is None:
            raise ValueError("Start time must include a time zone.")

        # Composition: the appointment holds the real customer and barber objects.
        self._customer = customer
        self._barber = barber
        # A tuple, not a list, so items can't be added or removed from outside.
        self._items = tuple(AppointmentItem.from_service(s) for s in services)
        self._start_time = start_time
        self._status = AppointmentStatus.SCHEDULED
        self._tip = Decimal("0")
        self.id: int | None = None  # Set by the repository once the appointment is saved

    @classmethod
    def restore(
        cls,
        *,
        appointment_id: int,
        customer: Customer,
        barber: Barber,
        items: tuple[AppointmentItem, ...],
        start_time: datetime,
        status: AppointmentStatus,
        tip: Decimal,
    ) -> "Appointment":
        """Rebuild an appointment that already exists, e.g. loaded from the database.

        The booking rules are NOT checked again: they applied when it was booked.
        A barber who has left, or a price that has changed since, must not make
        old appointments impossible to load.

        Raises:
            ValueError: If there are no items.
        """
        if not items:
            raise ValueError("A stored appointment must have at least one item.")

        appointment = cls.__new__(cls)  # Create the object WITHOUT running __init__
        appointment._customer = customer
        appointment._barber = barber
        appointment._items = tuple(items)
        appointment._start_time = start_time
        appointment._status = status
        appointment._tip = tip
        appointment.id = appointment_id
        return appointment

    # ---------- Read-only data ----------

    @property
    def customer(self) -> Customer:
        return self._customer

    @property
    def barber(self) -> Barber:
        return self._barber

    @property
    def items(self) -> tuple[AppointmentItem, ...]:
        return self._items

    @property
    def start_time(self) -> datetime:
        return self._start_time

    @property
    def status(self) -> AppointmentStatus:
        return self._status

    @property
    def tip(self) -> Decimal:
        return self._tip

    # ---------- Calculated values (computed each time, never stored) ----------

    @property
    def total_duration(self) -> int:
        """Total length in minutes: the sum of all services."""
        return sum(item.duration_minutes for item in self._items)

    @property
    def total_price(self) -> Decimal:
        """Total price for the services, using the booking-time prices. Tip not included."""
        return sum((item.price for item in self._items), Decimal("0"))

    @property
    def end_time(self) -> datetime:
        """When the appointment ends: start time plus total duration."""
        return self._start_time + timedelta(minutes=self.total_duration)

    # ---------- Status changes ----------

    def complete(self, tip: Decimal = Decimal("0")) -> None:
        """Mark the appointment as completed, optionally with a tip.

        Raises:
            ValueError: If the appointment is not scheduled or the tip is negative.
            TypeError: If the tip is not a Decimal.
        """
        # Check everything first, so a bad tip can't leave a half-completed appointment.
        self._ensure_scheduled()
        if not isinstance(tip, Decimal):
            raise TypeError("Tip must be a Decimal.")
        if tip < 0:
            raise ValueError("Tip cannot be negative.")

        self._tip = tip
        self._status = AppointmentStatus.COMPLETED

    def cancel(self) -> None:
        """Cancel the appointment.

        Raises:
            ValueError: If the appointment is not scheduled.
        """
        self._ensure_scheduled()
        self._status = AppointmentStatus.CANCELLED

    def mark_no_show(self) -> None:
        """Mark that the customer did not show up.

        Raises:
            ValueError: If the appointment is not scheduled.
        """
        self._ensure_scheduled()
        self._status = AppointmentStatus.NO_SHOW

    def _ensure_scheduled(self) -> None:
        """Only a scheduled appointment can change. Final states are permanent."""
        if self._status is not AppointmentStatus.SCHEDULED:
            raise ValueError(
                f"Cannot change an appointment that is {self._status.value}."
            )

    # ---------- Time logic ----------

    def overlaps_with(self, other: "Appointment") -> bool:
        """Return True if the two appointments share any time.

        Two time ranges overlap when each one starts before the other ends.
        Back-to-back appointments (one ends at 10:30, the next starts at
        10:30) do not overlap.
        """
        return self.start_time < other.end_time and other.start_time < self.end_time
