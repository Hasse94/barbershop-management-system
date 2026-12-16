"""Barber endpoints: /barbers"""

from fastapi import APIRouter, status

from barbershop.api.dependencies import SessionDep
from barbershop.api.lookups import get_or_404
from barbershop.api.schemas import BarberCreate, BarberRead
from barbershop.barber import Barber
from barbershop.repositories import BarberRepository

router = APIRouter(prefix="/barbers", tags=["barbers"])


@router.post("", response_model=BarberRead, status_code=status.HTTP_201_CREATED)
def create_barber(data: BarberCreate, session: SessionDep) -> Barber:
    """Add a barber. The domain class validates the name and phone."""
    barber = BarberRepository(session).add(Barber(data.name, data.phone))
    session.commit()
    return barber


@router.get("", response_model=list[BarberRead])
def list_barbers(session: SessionDep) -> list[Barber]:
    """List all barbers, active and inactive."""
    return BarberRepository(session).list_all()


@router.get("/{barber_id}", response_model=BarberRead)
def get_barber(barber_id: int, session: SessionDep) -> Barber:
    """Get one barber by id."""
    return get_or_404(BarberRepository(session), barber_id, "Barber")


@router.post("/{barber_id}/deactivate", response_model=BarberRead)
def deactivate_barber(barber_id: int, session: SessionDep) -> Barber:
    """Remove a barber with a soft delete: their history is kept."""
    repository = BarberRepository(session)
    barber = get_or_404(repository, barber_id, "Barber")
    barber.deactivate()
    repository.update(barber)
    session.commit()
    return barber
