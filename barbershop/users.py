"""User accounts and roles."""

from dataclasses import dataclass
from enum import Enum

from barbershop.validators import validate_email


class Role(Enum):
    """What kind of user someone is. Decides what they are allowed to do."""

    OWNER = "owner"
    BARBER = "barber"
    CUSTOMER = "customer"


@dataclass
class User:
    """A login account, linked to a barber or a customer depending on the role."""

    email: str
    password_hash: str
    role: Role
    barber_id: int | None = None
    customer_id: int | None = None
    is_active: bool = True
    id: int | None = None

    def __post_init__(self) -> None:
        """Check the rules right after the dataclass sets the fields.

        Raises:
            ValueError: If the email is invalid or the role and links don't match.
        """
        self.email = validate_email(self.email)
        links = (self.barber_id is not None, self.customer_id is not None)
        allowed = {
            Role.OWNER: (False, False),
            Role.BARBER: (True, False),
            Role.CUSTOMER: (False, True),
        }
        if links != allowed[self.role]:
            raise ValueError(f"A {self.role.value} account has the wrong barber/customer link.")
