"""Barber endpoints: /barbers

Any logged-in user may see the barbers; only the owner may change them.
"""

from fastapi import APIRouter, status

from barbershop.api.dependencies import CurrentUserDep, SessionDep
from barbershop.api.lookups import get_or_404
from barbershop.api.permissions import OwnerDep
from barbershop.api.schemas import BarberCreate, BarberRead
from barbershop.barber import Barber
from barbershop.repositories import BarberRepository

router = APIRouter(prefix="/barbers", tags=["barbers"])


@router.post("", response_model=BarberRead, status_code=status.HTTP_201_CREATED)
def create_barber(data: BarberCreate, session: SessionDep, owner: OwnerDep) -> Barber:
    """Owner only: add a barber. The domain class validates the name and phone."""
    barber = BarberRepository(session).add(Barber(data.name, data.phone))
    session.commit()
    return barber


@router.get("", response_model=list[BarberRead])
def list_barbers(session: SessionDep, user: CurrentUserDep) -> list[Barber]:
    """List all barbers, active and inactive."""
    return BarberRepository(session).list_all()


@router.get("/{barber_id}", response_model=BarberRead)
def get_barber(barber_id: int, session: SessionDep, user: CurrentUserDep) -> Barber:
    """Get one barber by id."""
    return get_or_404(BarberRepository(session), barber_id, "Barber")


@router.post("/{barber_id}/deactivate", response_model=BarberRead)
def deactivate_barber(barber_id: int, session: SessionDep, owner: OwnerDep) -> Barber:
    """Owner only: remove a barber with a soft delete. Their history is kept."""
    repository = BarberRepository(session)
    barber = get_or_404(repository, barber_id, "Barber")
    barber.deactivate()
    repository.update(barber)
    session.commit()
    return barber
