"""Barber endpoints: /barbers

Anyone may see the active barbers, without private details.
Only the owner sees phone numbers and inactive barbers, and makes changes.
"""

from fastapi import APIRouter, HTTPException, status

from barbershop.api.dependencies import SessionDep
from barbershop.api.lookups import get_or_404
from barbershop.api.permissions import OwnerDep
from barbershop.api.schemas import BarberCreate, BarberPublic, BarberRead, WorkingHoursItem
from barbershop.barber import Barber
from barbershop.repositories import BarberRepository, ScheduleRepository

router = APIRouter(prefix="/barbers", tags=["barbers"])


def _public_barber(barber: Barber, schedules: ScheduleRepository) -> BarberPublic:
    """Pick out the fields that are safe to show to anyone."""
    hours = schedules.get(barber.id).working_hours
    return BarberPublic(
        id=barber.id,
        name=barber.name,
        working_hours=[WorkingHoursItem.model_validate(h) for h in hours],
    )


@router.post("", response_model=BarberRead, status_code=status.HTTP_201_CREATED)
def create_barber(data: BarberCreate, session: SessionDep, owner: OwnerDep) -> Barber:
    """Owner only: add a barber. The domain class validates the name and phone."""
    barber = BarberRepository(session).add(Barber(data.name, data.phone))
    session.commit()
    return barber


@router.get("", response_model=list[BarberPublic])
def list_barbers(session: SessionDep) -> list[BarberPublic]:
    """Public: the active barbers and their weekly hours."""
    schedules = ScheduleRepository(session)
    return [
        _public_barber(barber, schedules)
        for barber in BarberRepository(session).list_all()
        if barber.is_active
    ]


# Must stay above /{barber_id}, or "manage" would be read as a barber id.
@router.get("/manage", response_model=list[BarberRead])
def list_barbers_for_owner(session: SessionDep, owner: OwnerDep) -> list[Barber]:
    """Owner only: every barber, active and inactive, with phone numbers."""
    return BarberRepository(session).list_all()


@router.get("/{barber_id}", response_model=BarberPublic)
def get_barber(barber_id: int, session: SessionDep) -> BarberPublic:
    """Public: one active barber. An inactive one gives 404, like a missing one."""
    barber = get_or_404(BarberRepository(session), barber_id, "Barber")
    if not barber.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Barber not found.")
    return _public_barber(barber, ScheduleRepository(session))


@router.post("/{barber_id}/deactivate", response_model=BarberRead)
def deactivate_barber(barber_id: int, session: SessionDep, owner: OwnerDep) -> Barber:
    """Owner only: remove a barber with a soft delete. Their history is kept."""
    repository = BarberRepository(session)
    barber = get_or_404(repository, barber_id, "Barber")
    barber.deactivate()
    repository.update(barber)
    session.commit()
    return barber
