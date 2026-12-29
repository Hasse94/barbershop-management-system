"""Customer endpoints: /customers

Customers are personal data (GDPR): only the owner, or the customer
themselves, may see or change a customer. Barbers get 403.
Customers create their own account through POST /auth/register;
POST /customers is for the owner, e.g. for a customer who phones in.
"""

from fastapi import APIRouter, status

from barbershop.api.dependencies import SessionDep
from barbershop.api.lookups import get_or_404
from barbershop.api.pagination import DEFAULT_LIMIT, LimitParam, OffsetParam, Page
from barbershop.api.permissions import OwnerDep, OwnerOrCustomerDep, ensure_own_customer
from barbershop.api.schemas import CustomerContactUpdate, CustomerCreate, CustomerRead
from barbershop.customer import Customer
from barbershop.repositories import CustomerRepository

router = APIRouter(prefix="/customers", tags=["customers"])


@router.post("", response_model=CustomerRead, status_code=status.HTTP_201_CREATED)
def register_customer(data: CustomerCreate, session: SessionDep, owner: OwnerDep) -> Customer:
    """Owner only: add a customer without an account. A duplicate email gives 409."""
    customer = CustomerRepository(session).add(Customer(data.name, data.phone, data.email))
    session.commit()
    return customer


@router.get("", response_model=Page[CustomerRead])
def list_customers(
    session: SessionDep, owner: OwnerDep, limit: LimitParam = DEFAULT_LIMIT, offset: OffsetParam = 0
) -> Page[CustomerRead]:
    """Owner only: one page of customers, oldest first. Example: ?limit=20&offset=40"""
    customers, total = CustomerRepository(session).list_page(limit, offset)
    items = [CustomerRead.model_validate(customer) for customer in customers]
    return Page[CustomerRead](items=items, total=total, limit=limit, offset=offset)


@router.get("/{customer_id}", response_model=CustomerRead)
def get_customer(customer_id: int, session: SessionDep, user: OwnerOrCustomerDep) -> Customer:
    """Get one customer. A customer may only see their own profile."""
    ensure_own_customer(user, customer_id)
    return get_or_404(CustomerRepository(session), customer_id, "Customer")


@router.patch("/{customer_id}", response_model=CustomerRead)
def update_customer_contact(
    customer_id: int, data: CustomerContactUpdate, session: SessionDep, user: OwnerOrCustomerDep
) -> Customer:
    """Change the phone number, the email, or both. Fields left out stay the same."""
    ensure_own_customer(user, customer_id)
    repository = CustomerRepository(session)
    customer = get_or_404(repository, customer_id, "Customer")
    customer.update_contact(phone=data.phone, email=data.email)  # All-or-nothing, from Phase 1
    repository.update(customer)
    session.commit()
    return customer
