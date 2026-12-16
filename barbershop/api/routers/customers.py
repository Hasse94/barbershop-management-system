"""Customer endpoints: /customers

Customers are personal data (GDPR). In Phase 4 these endpoints get locked
behind login, so only the owner, or the customer themselves, can use them.
"""

from fastapi import APIRouter, status

from barbershop.api.dependencies import SessionDep
from barbershop.api.lookups import get_or_404
from barbershop.api.schemas import CustomerContactUpdate, CustomerCreate, CustomerRead
from barbershop.customer import Customer
from barbershop.repositories import CustomerRepository

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED)
def register_customer(data: CustomerCreate, session: SessionDep) -> Customer:
    """Register a customer. A duplicate email is refused with 409."""
    customer = CustomerRepository(session).add(Customer(data.name, data.phone, data.email))
    session.commit()
    return customer


@router.get("", response_model=list[CustomerRead])
def list_customers(session: SessionDep) -> list[Customer]:
    """List all customers."""
    return CustomerRepository(session).list_all()


@router.get("/{customer_id}", response_model=CustomerRead)
def get_customer(customer_id: int, session: SessionDep) -> Customer:
    """Get one customer by id."""
    return get_or_404(CustomerRepository(session), customer_id, "Customer")


@router.patch("/{customer_id}", response_model=CustomerRead)
def update_customer_contact(
    customer_id: int, data: CustomerContactUpdate, session: SessionDep
) -> Customer:
    """Change the phone number, the email, or both. Fields left out stay the same."""
    repository = CustomerRepository(session)
    customer = get_or_404(repository, customer_id, "Customer")
    customer.update_contact(phone=data.phone, email=data.email)  # All-or-nothing, from Phase 1
    repository.update(customer)
    session.commit()
    return customer
