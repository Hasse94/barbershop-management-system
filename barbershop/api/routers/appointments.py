"""Appointment endpoints: /appointments

The routers stay thin: all booking logic lives in BookingService.
Who may do what is checked here, following docs/security-design.md:
- Customers book for themselves, and see or cancel only their own appointments.
- Barbers see, complete, cancel or mark no-show only their own appointments.
- The owner may do everything.
"""

from fastapi import APIRouter, status

from barbershop.api.dependencies import CurrentUserDep, SessionDep
from barbershop.api.permissions import OwnerOrBarberDep, OwnerOrCustomerDep, can_see_appointment
from barbershop.api.schemas import AppointmentCompletion, AppointmentCreate, AppointmentRead
from barbershop.appointment import Appointment, AppointmentStatus
from barbershop.booking import BookingService
from barbershop.users import Role, User

router = APIRouter(prefix="/appointments", tags=["appointments"])


def _load_own(booking: BookingService, appointment_id: int, user: User) -> Appointment:
    """Load an appointment the user may see.

    Raises:
        LookupError: If it doesn't exist, or belongs to someone else (→ 404 both times).
    """
    appointment = booking.get(appointment_id)
    if not can_see_appointment(user, appointment):
        raise LookupError("Appointment not found.")  # Same answer as a missing one
    return appointment


@router.post("", response_model=AppointmentRead, status_code=status.HTTP_201_CREATED)
def book_appointment(
    data: AppointmentCreate, session: SessionDep, user: OwnerOrCustomerDep
) -> AppointmentRead:
    """Book an appointment. Refused if the barber is busy or the time is in the past.

    A customer always books for themselves: the customer id comes from the
    token, and any customer_id in the body is ignored. The owner must send one.
    """
    if user.role is Role.CUSTOMER:
        customer_id = user.customer_id
    elif data.customer_id is None:
        raise ValueError("customer_id is required when the owner books.")
    else:
        customer_id = data.customer_id

    appointment = BookingService(session).book(
        customer_id, data.barber_id, data.service_ids, data.start_time
    )
    session.commit()
    return AppointmentRead.from_domain(appointment)


@router.get("", response_model=list[AppointmentRead])
def list_barber_appointments(
    session: SessionDep,
    user: OwnerOrBarberDep,
    barber_id: int | None = None,
    status: AppointmentStatus | None = None,
) -> list[AppointmentRead]:
    """A barber's appointments, earliest first. Example: ?barber_id=1&status=scheduled

    A barber always gets their own list and may leave out barber_id.
    The owner must send barber_id.
    """
    if user.role is Role.BARBER:
        if barber_id not in (None, user.barber_id):
            raise LookupError("Barber not found.")  # Another barber's list → 404
        barber_id = user.barber_id
    elif barber_id is None:
        raise ValueError("barber_id is required.")

    appointments = BookingService(session).list_for_barber(barber_id, status)
    return [AppointmentRead.from_domain(a) for a in appointments]


@router.get("/{appointment_id}", response_model=AppointmentRead)
def get_appointment(
    appointment_id: int, session: SessionDep, user: CurrentUserDep
) -> AppointmentRead:
    """Get one appointment, if it is the user's own."""
    return AppointmentRead.from_domain(_load_own(BookingService(session), appointment_id, user))


@router.post("/{appointment_id}/complete", response_model=AppointmentRead)
def complete_appointment(
    appointment_id: int,
    session: SessionDep,
    user: OwnerOrBarberDep,
    data: AppointmentCompletion | None = None,
) -> AppointmentRead:
    """Mark as completed. The body is optional: {"tip": "50"}"""
    booking = BookingService(session)
    _load_own(booking, appointment_id, user)
    tip = data.tip if data is not None else AppointmentCompletion().tip
    appointment = booking.complete(appointment_id, tip)
    session.commit()
    return AppointmentRead.from_domain(appointment)


@router.post("/{appointment_id}/cancel", response_model=AppointmentRead)
def cancel_appointment(
    appointment_id: int, session: SessionDep, user: CurrentUserDep
) -> AppointmentRead:
    """Cancel. The time slot becomes free for a new booking."""
    booking = BookingService(session)
    _load_own(booking, appointment_id, user)
    appointment = booking.cancel(appointment_id)
    session.commit()
    return AppointmentRead.from_domain(appointment)


@router.post("/{appointment_id}/no-show", response_model=AppointmentRead)
def mark_no_show(
    appointment_id: int, session: SessionDep, user: OwnerOrBarberDep
) -> AppointmentRead:
    """Mark that the customer didn't come."""
    booking = BookingService(session)
    _load_own(booking, appointment_id, user)
    appointment = booking.mark_no_show(appointment_id)
    session.commit()
    return AppointmentRead.from_domain(appointment)
