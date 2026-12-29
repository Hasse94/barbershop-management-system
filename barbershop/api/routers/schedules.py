"""Schedule endpoints: working hours, days off and free times, under /barbers/{barber_id}.

A schedule shows days off, so only the owner and that barber may see it.
Only the owner may change it.
Free times are public: no login needed.
"""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Response, status

from barbershop.api.dependencies import SessionDep
from barbershop.api.lookups import get_or_404
from barbershop.api.permissions import OwnerDep, OwnerOrBarberDep, ensure_own_schedule
from barbershop.api.schemas import (
    AvailabilityRead,
    ScheduleRead,
    TimeOffCreate,
    WorkingHoursItem,
)
from barbershop.booking import BookingService
from barbershop.repositories import BarberRepository, ScheduleRepository
from barbershop.schedule import WorkingHours

router = APIRouter(prefix="/barbers", tags=["schedules"])


def _schedule_response(repository: ScheduleRepository, barber_id: int) -> ScheduleRead:
    """Load a barber's schedule and shape it for the API."""
    schedule = repository.get(barber_id)
    return ScheduleRead(
        barber_id=barber_id,
        working_hours=[WorkingHoursItem.model_validate(h) for h in schedule.working_hours],
        time_off=list(schedule.time_off),
    )


@router.get("/{barber_id}/schedule", response_model=ScheduleRead)
def get_schedule(barber_id: int, session: SessionDep, user: OwnerOrBarberDep) -> ScheduleRead:
    """The owner, or the barber themself: working hours and days off."""
    ensure_own_schedule(user, barber_id)
    get_or_404(BarberRepository(session), barber_id, "Barber")
    return _schedule_response(ScheduleRepository(session), barber_id)


@router.put("/{barber_id}/working-hours", response_model=ScheduleRead)
def set_working_hours(
    barber_id: int, data: list[WorkingHoursItem], session: SessionDep, owner: OwnerDep
) -> ScheduleRead:
    """Owner only: replace the barber's whole week. Weekdays left out become days off.

    Example body: [{"weekday": 0, "start_time": "09:00", "end_time": "18:00"}]
    """
    get_or_404(BarberRepository(session), barber_id, "Barber")
    repository = ScheduleRepository(session)
    repository.replace_working_hours(
        barber_id, [WorkingHours(h.weekday, h.start_time, h.end_time) for h in data]
    )
    session.commit()
    return _schedule_response(repository, barber_id)


@router.post(
    "/{barber_id}/time-off", response_model=ScheduleRead, status_code=status.HTTP_201_CREATED
)
def add_time_off(
    barber_id: int, data: TimeOffCreate, session: SessionDep, owner: OwnerDep
) -> ScheduleRead:
    """Owner only: give the barber a day off. The same date twice gives 409."""
    get_or_404(BarberRepository(session), barber_id, "Barber")
    repository = ScheduleRepository(session)
    repository.add_time_off(barber_id, data.day)
    session.commit()
    return _schedule_response(repository, barber_id)


@router.delete("/{barber_id}/time-off/{day}", status_code=status.HTTP_204_NO_CONTENT)
def remove_time_off(barber_id: int, day: date, session: SessionDep, owner: OwnerDep) -> Response:
    """Owner only: remove a day off. Answers 204 with an empty body."""
    if not ScheduleRepository(session).remove_time_off(barber_id, day):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Day off not found.")
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{barber_id}/availability", response_model=AvailabilityRead)
def get_availability(
    barber_id: int,
    day: Annotated[date, Query(alias="date")],
    service_ids: Annotated[list[int], Query(max_length=10)],
    session: SessionDep,
) -> AvailabilityRead:
    """Public: the free start times for the chosen services. Never shows who booked the rest.

    Example: /barbers/1/availability?date=2030-01-15&service_ids=1&service_ids=2
    """
    minutes, times = BookingService(session).availability(barber_id, service_ids, day)
    return AvailabilityRead(
        barber_id=barber_id, day=day, duration_minutes=minutes, free_start_times=times
    )
