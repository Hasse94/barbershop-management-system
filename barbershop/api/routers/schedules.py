"""Schedule endpoints: /barbers/{barber_id}/schedule, working hours and days off.

Any logged-in user may see a schedule; only the owner may change it.
"""

from datetime import date

from fastapi import APIRouter, HTTPException, Response, status

from barbershop.api.dependencies import CurrentUserDep, SessionDep
from barbershop.api.lookups import get_or_404
from barbershop.api.permissions import OwnerDep
from barbershop.api.schemas import ScheduleRead, TimeOffCreate, WorkingHoursItem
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
def get_schedule(barber_id: int, session: SessionDep, user: CurrentUserDep) -> ScheduleRead:
    """A barber's working hours and days off."""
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
