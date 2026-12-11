"""Barber endpoints: /barbers"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from barbershop.api.dependencies import get_session
from barbershop.api.schemas import BarberCreate, BarberRead
from barbershop.barber import Barber
from barbershop.repositories import BarberRepository

router = APIRouter(prefix="/barbers", tags=["barbers"])

# "This endpoint needs a database session": FastAPI calls get_session for us.
SessionDep = Annotated[Session, Depends(get_session)]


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
    return _get_or_404(BarberRepository(session), barber_id)


@router.post("/{barber_id}/deactivate", response_model=BarberRead)
def deactivate_barber(barber_id: int, session: SessionDep) -> Barber:
    """Remove a barber with a soft delete: their history is kept."""
    repository = BarberRepository(session)
    barber = _get_or_404(repository, barber_id)
    barber.deactivate()
    repository.update(barber)
    session.commit()
    return barber


def _get_or_404(repository: BarberRepository, barber_id: int) -> Barber:
    """Load a barber, or answer 404 Not Found."""
    barber = repository.get(barber_id)
    if barber is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Barber not found.")
    return barber
