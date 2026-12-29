"""Who may do what: role checks and "own data only" checks for the routers.

Two kinds of checks, matching docs/security-design.md:
- Role checks (403): "is this kind of user allowed to do this at all?"
- Ownership checks (404): "is this the user's own customer or appointment?"
  Someone else's data gets 404, so the answer doesn't confirm it exists.
"""

from typing import Annotated

from fastapi import Depends, HTTPException, status

from barbershop.api.dependencies import CurrentUserDep
from barbershop.appointment import Appointment
from barbershop.users import Role, User


def require_roles(*roles: Role):
    """Build a dependency that lets only the given roles through.

    Example: Depends(require_roles(Role.OWNER)) → only the owner gets in.

    Raises:
        HTTPException 401: No valid token (from get_current_user).
        HTTPException 403: Logged in, but with a role that isn't allowed.
    """

    def check_role(user: CurrentUserDep) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="You are not allowed to do this."
            )
        return user

    return check_role


# Shortcuts for endpoints: the type says who may call it.
OwnerDep = Annotated[User, Depends(require_roles(Role.OWNER))]
OwnerOrBarberDep = Annotated[User, Depends(require_roles(Role.OWNER, Role.BARBER))]
OwnerOrCustomerDep = Annotated[User, Depends(require_roles(Role.OWNER, Role.CUSTOMER))]


def ensure_own_customer(user: User, customer_id: int) -> None:
    """Let the owner through, and a customer only to their own profile.

    Raises:
        LookupError: For someone else's profile (→ 404, same as a missing one).
    """
    if user.role is Role.OWNER or user.customer_id == customer_id:
        return
    raise LookupError("Customer not found.")


def ensure_own_schedule(user: User, barber_id: int) -> None:
    """Let the owner through, and a barber only to their own schedule.

    Raises:
        LookupError: For another barber's schedule (→ 404).
    """
    if user.role is Role.OWNER or user.barber_id == barber_id:
        return
    raise LookupError("Barber not found.")


def can_see_appointment(user: User, appointment: Appointment) -> bool:
    """True if the appointment belongs to this user, or the user is the owner."""
    if user.role is Role.OWNER:
        return True
    if user.role is Role.BARBER:
        return appointment.barber.id == user.barber_id
    return appointment.customer.id == user.customer_id
