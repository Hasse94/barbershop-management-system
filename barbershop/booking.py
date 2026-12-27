"""BookingService: books appointments and changes their status, using the database.

This is the service layer: it carries out one business action at a time,
using the repositories to load and save, and the domain classes for the rules.
It doesn't know about HTTP, so any caller (the API, a script, a test) can use it.
"""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from barbershop.appointment import Appointment, AppointmentStatus
from barbershop.repositories import (
    AppointmentRepository,
    BarberRepository,
    CustomerRepository,
    ScheduleRepository,
    ServiceRepository,
)


class BookingService:
    """Books appointments and moves them through their statuses."""

    def __init__(self, session: Session) -> None:
        self._appointments = AppointmentRepository(session)
        self._barbers = BarberRepository(session)
        self._customers = CustomerRepository(session)
        self._services = ServiceRepository(session)
        self._schedules = ScheduleRepository(session)

    def book(
        self,
        customer_id: int,
        barber_id: int,
        service_ids: list[int],
        start_time: datetime,
        now: datetime | None = None,
    ) -> Appointment:
        """Book an appointment after checking every booking rule.

        Raises:
            LookupError: If the customer, barber or a service doesn't exist.
            ValueError: If a booking rule is broken: no services, inactive
                barber or service, no time zone, time in the past, outside
                the barber's working hours, or the barber is already booked then.
        """
        # 1. Load everything. A missing id is a LookupError (→ 404 in the API).
        customer = self._require(self._customers, customer_id, "Customer")
        barber = self._require(self._barbers, barber_id, "Barber")
        services = [self._require(self._services, sid, "Service") for sid in service_ids]

        # 2. The domain checks its own rules (services, active, time zone).
        appointment = Appointment(customer, barber, services, start_time)

        # 3. Rules that need the clock, the schedule or the other appointments.
        if now is None:
            now = datetime.now(timezone.utc)
        if appointment.start_time <= now:
            raise ValueError("Cannot book an appointment in the past.")
        if not self._schedules.get(barber_id).covers(appointment.start_time, appointment.end_time):
            raise ValueError("The barber isn't working at that time.")
        if self._is_barber_busy(appointment):
            raise ValueError("The barber is already booked at that time.")

        # 4. Every check passed: save it.
        return self._appointments.add(appointment)

    def get(self, appointment_id: int) -> Appointment:
        """Load one appointment.

        Raises:
            LookupError: If it doesn't exist.
        """
        return self._require(self._appointments, appointment_id, "Appointment")

    def list_for_barber(
        self, barber_id: int, status: AppointmentStatus | None = None
    ) -> list[Appointment]:
        """One barber's appointments, earliest first, optionally filtered by status."""
        appointments = self._appointments.list_for_barber(barber_id)
        if status is not None:
            appointments = [a for a in appointments if a.status is status]
        return appointments

    def complete(self, appointment_id: int, tip: Decimal = Decimal("0")) -> Appointment:
        """Mark an appointment as completed, with an optional tip."""
        appointment = self.get(appointment_id)
        appointment.complete(tip)  # The domain checks the status and tip rules
        self._appointments.update(appointment)
        return appointment

    def cancel(self, appointment_id: int) -> Appointment:
        """Cancel an appointment. The time slot becomes free again."""
        appointment = self.get(appointment_id)
        appointment.cancel()
        self._appointments.update(appointment)
        return appointment

    def mark_no_show(self, appointment_id: int) -> Appointment:
        """Mark that the customer didn't come."""
        appointment = self.get(appointment_id)
        appointment.mark_no_show()
        self._appointments.update(appointment)
        return appointment

    # ---------- Internal helpers ----------

    def _is_barber_busy(self, new: Appointment) -> bool:
        """True if the new appointment overlaps one of the barber's scheduled appointments."""
        scheduled = self.list_for_barber(new.barber.id, AppointmentStatus.SCHEDULED)
        return any(new.overlaps_with(existing) for existing in scheduled)

    @staticmethod
    def _require(repository, obj_id: int, label: str):
        """Load an object, or raise LookupError if it doesn't exist."""
        obj = repository.get(obj_id)
        if obj is None:
            raise LookupError(f"{label} not found.")
        return obj
