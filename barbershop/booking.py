"""BookingService: books appointments and changes their status, using the database.

This is the service layer: it carries out one business action at a time,
using the repositories to load and save, and the domain classes for the rules.
It doesn't know about HTTP, so any caller (the API, a script, a test) can use it.
"""

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from barbershop.appointment import Appointment, AppointmentStatus
from barbershop.availability import free_start_times
from barbershop.repositories import (
    AppointmentRepository,
    BarberRepository,
    CustomerRepository,
    ScheduleRepository,
    ServiceRepository,
)
from barbershop.schedule import SHOP_TIMEZONE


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

    def availability(
        self,
        barber_id: int,
        service_ids: list[int],
        day: date,
        now: datetime | None = None,
    ) -> tuple[int, list[datetime]]:
        """The free start times for these services with one barber on one day.

        Returns:
            The booking's length in minutes, and the free start times. The list is
            empty if the barber is inactive or not working, or the day has passed.

        Raises:
            LookupError: If the barber or a service doesn't exist.
            ValueError: If no service is chosen, or a service is inactive.
        """
        barber = self._require(self._barbers, barber_id, "Barber")
        services = [self._require(self._services, sid, "Service") for sid in service_ids]
        if not services:
            raise ValueError("Choose at least one service.")
        if any(not service.is_active for service in services):
            raise ValueError("Cannot book an inactive service.")
        minutes = sum(service.duration_minutes for service in services)

        if now is None:
            now = datetime.now(timezone.utc)
        shift = self._schedules.get(barber_id).shift_on(day)
        if not barber.is_active or shift is None or shift[1] <= now:
            return minutes, []

        # Look one day back too: an earlier appointment could reach into the shift.
        shift_start, shift_end = shift
        booked = self._appointments.list_scheduled_between(
            barber_id, shift_start - timedelta(days=1), shift_end
        )
        busy = [(a.start_time, a.end_time) for a in booked]
        return minutes, free_start_times(shift, timedelta(minutes=minutes), busy, now)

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

    def page_for_barber(
        self,
        barber_id: int,
        limit: int,
        offset: int,
        status: AppointmentStatus | None = None,
        first_day: date | None = None,
        last_day: date | None = None,
    ) -> tuple[list[Appointment], int]:
        """One page of a barber's appointments, and how many match in total.

        first_day and last_day are Stockholm dates, both included. Either may be left out.

        Raises:
            ValueError: If last_day is before first_day, or too far in the future.
        """
        if first_day is not None and last_day is not None and last_day < first_day:
            raise ValueError("The period must end on or after the day it starts.")
        if last_day == date.max:
            raise ValueError("The end date is too far in the future.")

        start = end = None
        if first_day is not None:
            start = datetime.combine(first_day, time.min, SHOP_TIMEZONE)
        if last_day is not None:
            end = datetime.combine(last_day + timedelta(days=1), time.min, SHOP_TIMEZONE)
        return self._appointments.list_page_for_barber(
            barber_id, limit, offset, status, start, end
        )

    def complete(
        self, appointment_id: int, tip: Decimal = Decimal("0"), now: datetime | None = None
    ) -> Appointment:
        """Mark an appointment as completed, with an optional tip.

        Raises:
            ValueError: If it hasn't started yet, or isn't scheduled.
        """
        appointment = self.get(appointment_id)
        self._ensure_started(appointment, now)
        appointment.complete(tip)  # The domain checks the status and tip rules
        self._appointments.update(appointment)
        return appointment

    def cancel(self, appointment_id: int) -> Appointment:
        """Cancel an appointment. The time slot becomes free again."""
        appointment = self.get(appointment_id)
        appointment.cancel()
        self._appointments.update(appointment)
        return appointment

    def mark_no_show(self, appointment_id: int, now: datetime | None = None) -> Appointment:
        """Mark that the customer didn't come.

        Raises:
            ValueError: If it hasn't started yet, or isn't scheduled.
        """
        appointment = self.get(appointment_id)
        self._ensure_started(appointment, now)
        appointment.mark_no_show()
        self._appointments.update(appointment)
        return appointment

    # ---------- Internal helpers ----------

    def _is_barber_busy(self, new: Appointment) -> bool:
        """True if the new appointment overlaps one of the barber's scheduled appointments."""
        scheduled = self.list_for_barber(new.barber.id, AppointmentStatus.SCHEDULED)
        return any(new.overlaps_with(existing) for existing in scheduled)

    @staticmethod
    def _ensure_started(appointment: Appointment, now: datetime | None) -> None:
        """Nobody can have come, or failed to come, before the start time."""
        if now is None:
            now = datetime.now(timezone.utc)
        if appointment.start_time > now:
            raise ValueError("The appointment hasn't started yet.")

    @staticmethod
    def _require(repository, obj_id: int, label: str):
        """Load an object, or raise LookupError if it doesn't exist."""
        obj = repository.get(obj_id)
        if obj is None:
            raise LookupError(f"{label} not found.")
        return obj
