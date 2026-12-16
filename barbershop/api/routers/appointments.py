"""Appointment endpoints: /appointments

The routers stay thin: all booking logic lives in BookingService.
"""

from fastapi import APIRouter, status

from barbershop.api.dependencies import SessionDep
from barbershop.api.schemas import AppointmentCompletion, AppointmentCreate, AppointmentRead
from barbershop.appointment import AppointmentStatus
from barbershop.booking import BookingService

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.post("", response_model=AppointmentRead, status_code=status.HTTP_201_CREATED)
def book_appointment(data: AppointmentCreate, session: SessionDep) -> AppointmentRead:
    """Book an appointment. Refused if the barber is busy or the time is in the past."""
    appointment = BookingService(session).book(
        data.customer_id, data.barber_id, data.service_ids, data.start_time
    )
    session.commit()
    return AppointmentRead.from_domain(appointment)


@router.get("", response_model=list[AppointmentRead])
def list_barber_appointments(
    barber_id: int, session: SessionDep, status: AppointmentStatus | None = None
) -> list[AppointmentRead]:
    """A barber's appointments, earliest first. Example: ?barber_id=1&status=scheduled"""
    appointments = BookingService(session).list_for_barber(barber_id, status)
    return [AppointmentRead.from_domain(a) for a in appointments]


@router.get("/{appointment_id}", response_model=AppointmentRead)
def get_appointment(appointment_id: int, session: SessionDep) -> AppointmentRead:
    """Get one appointment."""
    return AppointmentRead.from_domain(BookingService(session).get(appointment_id))


@router.post("/{appointment_id}/complete", response_model=AppointmentRead)
def complete_appointment(
    appointment_id: int, session: SessionDep, data: AppointmentCompletion | None = None
) -> AppointmentRead:
    """Mark as completed. The body is optional: {"tip": "50"}"""
    tip = data.tip if data is not None else AppointmentCompletion().tip
    appointment = BookingService(session).complete(appointment_id, tip)
    session.commit()
    return AppointmentRead.from_domain(appointment)


@router.post("/{appointment_id}/cancel", response_model=AppointmentRead)
def cancel_appointment(appointment_id: int, session: SessionDep) -> AppointmentRead:
    """Cancel. The time slot becomes free for a new booking."""
    appointment = BookingService(session).cancel(appointment_id)
    session.commit()
    return AppointmentRead.from_domain(appointment)


@router.post("/{appointment_id}/no-show", response_model=AppointmentRead)
def mark_no_show(appointment_id: int, session: SessionDep) -> AppointmentRead:
    """Mark that the customer didn't come."""
    appointment = BookingService(session).mark_no_show(appointment_id)
    session.commit()
    return AppointmentRead.from_domain(appointment)
