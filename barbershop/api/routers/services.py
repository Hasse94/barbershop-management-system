"""Service endpoints: /services"""

from fastapi import APIRouter, status

from barbershop.api.dependencies import SessionDep
from barbershop.api.lookups import get_or_404
from barbershop.api.schemas import ServiceCreate, ServicePriceUpdate, ServiceRead
from barbershop.repositories import ServiceRepository
from barbershop.service import Service

router = APIRouter(prefix="/services", tags=["services"])


@router.post("", response_model=ServiceRead, status_code=status.HTTP_201_CREATED)
def add_service(data: ServiceCreate, session: SessionDep) -> Service:
    """Add a service to the catalogue."""
    service = ServiceRepository(session).add(
        Service(data.name, data.price, data.duration_minutes)
    )
    session.commit()
    return service


@router.get("", response_model=list[ServiceRead])
def list_services(session: SessionDep, active_only: bool = False) -> list[Service]:
    """List services. Use ?active_only=true to show only bookable ones."""
    services = ServiceRepository(session).list_all()
    if active_only:
        services = [service for service in services if service.is_active]
    return services


@router.get("/{service_id}", response_model=ServiceRead)
def get_service(service_id: int, session: SessionDep) -> Service:
    """Get one service by id."""
    return get_or_404(ServiceRepository(session), service_id, "Service")


@router.patch("/{service_id}", response_model=ServiceRead)
def update_service_price(
    service_id: int, data: ServicePriceUpdate, session: SessionDep
) -> Service:
    """Change a service's price. Booked appointments keep their old price (snapshot)."""
    repository = ServiceRepository(session)
    service = get_or_404(repository, service_id, "Service")
    service.update_price(data.price)
    repository.update(service)
    session.commit()
    return service


@router.post("/{service_id}/deactivate", response_model=ServiceRead)
def deactivate_service(service_id: int, session: SessionDep) -> Service:
    """Stop offering a service (soft delete)."""
    repository = ServiceRepository(session)
    service = get_or_404(repository, service_id, "Service")
    service.deactivate()
    repository.update(service)
    session.commit()
    return service
