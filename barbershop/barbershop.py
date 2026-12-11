"""BarberShop: the manager that ties barbers, customers, services and appointments together."""

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from barbershop.appointment import Appointment, AppointmentStatus
from barbershop.barber import Barber
from barbershop.customer import Customer
from barbershop.service import Service
from barbershop.validators import validate_name


@dataclass(frozen=True)
class Earnings:
    """A barber's earnings for a period, with service revenue and tips kept apart."""

    service_revenue: Decimal
    tips: Decimal

    @property
    def total(self) -> Decimal:
        """Service revenue plus tips."""
        return self.service_revenue + self.tips


class BarberShop:
    """The barbershop: owns all barbers, customers, services and appointments.

    It is the single source of truth. Rules that need the whole picture,
    such as "is this barber already booked at 10:00?", live here,
    because a single appointment can't see the others.
    """

    def __init__(self, name: str) -> None:
        """Create an empty shop.

        Raises:
            ValueError: If the name is empty.
        """
        self.name = validate_name(name, "Shop name")
        # Private lists: everything is added through methods, so the rules always run.
        self._barbers: list[Barber] = []
        self._customers: list[Customer] = []
        self._services: list[Service] = []
        self._appointments: list[Appointment] = []

    # ---------- Read-only views ----------
    # Each property returns a tuple copy, so outside code can read but not add or remove.

    @property
    def barbers(self) -> tuple[Barber, ...]:
        """All barbers in the shop, active and inactive."""
        return tuple(self._barbers)

    @property
    def customers(self) -> tuple[Customer, ...]:
        """All registered customers."""
        return tuple(self._customers)

    @property
    def services(self) -> tuple[Service, ...]:
        """All services in the catalogue, active and inactive."""
        return tuple(self._services)

    @property
    def appointments(self) -> tuple[Appointment, ...]:
        """All appointments, in the order they were booked."""
        return tuple(self._appointments)

    # ---------- Barbers ----------

    def add_barber(self, barber: Barber) -> Barber:
        """Add a barber to the shop.

        Raises:
            ValueError: If the barber is already in the shop.
        """
        self._add_unique(barber, self._barbers, f"Barber {barber.name}")
        return barber

    def remove_barber(self, barber: Barber) -> None:
        """Remove a barber with a soft delete: deactivated, but history is kept.

        Raises:
            ValueError: If the barber is not in this shop.
        """
        self._ensure_registered(barber, self._barbers, f"Barber {barber.name}")
        barber.deactivate()

    # ---------- Customers ----------
    # Customer names are never put in error messages: errors can end up in logs,
    # and customer names are personal data (GDPR).

    def register_customer(self, customer: Customer) -> Customer:
        """Register a customer so they can book.

        Raises:
            ValueError: If the customer is already registered.
        """
        self._add_unique(customer, self._customers, "Customer")
        return customer

    # ---------- Services ----------

    def add_service(self, service: Service) -> Service:
        """Add a service to the shop's catalogue.

        Raises:
            ValueError: If the service is already in the catalogue.
        """
        self._add_unique(service, self._services, f"Service {service.name}")
        return service

    def remove_service(self, service: Service) -> None:
        """Stop offering a service (soft delete). Past appointments keep it.

        Raises:
            ValueError: If the service is not in this shop.
        """
        self._ensure_registered(service, self._services, f"Service {service.name}")
        service.deactivate()

    # ---------- Appointments ----------

    def book_appointment(
        self,
        customer: Customer,
        barber: Barber,
        services: list[Service],
        start_time: datetime,
        now: datetime | None = None,
    ) -> Appointment:
        """Book an appointment after checking all booking rules.

        Args:
            customer: A customer registered in this shop.
            barber: A barber in this shop.
            services: One or more services from this shop's catalogue.
            start_time: When the appointment starts (with a time zone).
            now: The current time. Leave it out in real use; tests pass a
                fixed time so the result doesn't depend on the clock.

        Raises:
            ValueError: If anyone or anything is not part of this shop, the
                time is in the past, or the barber is already booked then.
                Appointment's own checks (no services, inactive barber or
                service, missing time zone) also raise ValueError.
        """
        # 1. Everyone and everything must belong to this shop.
        self._ensure_registered(customer, self._customers, "Customer")
        self._ensure_registered(barber, self._barbers, f"Barber {barber.name}")
        for service in services:
            self._ensure_registered(service, self._services, f"Service {service.name}")

        # 2. Appointment checks its own rules (services, active status, time zone).
        appointment = Appointment(customer, barber, services, start_time)

        # 3. Rules that need the current time or the other appointments.
        if now is None:
            now = datetime.now(timezone.utc)
        if appointment.start_time <= now:
            raise ValueError("Cannot book an appointment in the past.")
        if self._is_barber_busy(appointment):
            raise ValueError("The barber is already booked at that time.")

        # 4. Every check passed: save it.
        self._appointments.append(appointment)
        return appointment

    def get_appointments(
        self,
        status: AppointmentStatus | None = None,
        barber: Barber | None = None,
    ) -> list[Appointment]:
        """Return appointments, optionally filtered by status and/or barber.

        Example: get_appointments(status=AppointmentStatus.CANCELLED)
        """
        return [
            appointment
            for appointment in self._appointments
            if (status is None or appointment.status is status)
            and (barber is None or appointment.barber is barber)
        ]

    # ---------- Earnings ----------

    def calculate_earnings(self, barber: Barber, start: datetime, end: datetime) -> Earnings:
        """Calculate a barber's earnings from completed appointments in a period.

        The period includes start and excludes end, so back-to-back periods
        (one day, then the next) never count the same appointment twice.

        Raises:
            ValueError: If end is not after start.
        """
        if end <= start:
            raise ValueError("The end of the period must be after the start.")

        completed = [
            appointment
            for appointment in self.get_appointments(AppointmentStatus.COMPLETED, barber)
            if start <= appointment.start_time < end
        ]
        service_revenue = sum((a.total_price for a in completed), Decimal("0"))
        tips = sum((a.tip for a in completed), Decimal("0"))
        return Earnings(service_revenue=service_revenue, tips=tips)

    # ---------- Internal helpers ----------

    def _is_barber_busy(self, new: Appointment) -> bool:
        """True if the new appointment overlaps the barber's scheduled appointments.

        Cancelled and no-show appointments don't block the time, so the
        slot can be booked again.
        """
        scheduled = self.get_appointments(AppointmentStatus.SCHEDULED, new.barber)
        return any(new.overlaps_with(existing) for existing in scheduled)

    @staticmethod
    def _add_unique(item: object, collection: list, label: str) -> None:
        """Add an item to a list, refusing duplicates."""
        if item in collection:
            raise ValueError(f"{label} is already added.")
        collection.append(item)

    @staticmethod
    def _ensure_registered(item: object, collection: list, label: str) -> None:
        """Raise an error if the item doesn't belong to this shop."""
        if item not in collection:
            raise ValueError(f"{label} is not registered in this shop.")
