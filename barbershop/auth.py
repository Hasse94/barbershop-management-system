"""AuthService: registration, login checks and owner creation."""

from sqlalchemy.orm import Session

from barbershop.customer import Customer
from barbershop.repositories import BarberRepository, CustomerRepository, UserRepository
from barbershop.security import dummy_hash, hash_password, validate_password, verify_password
from barbershop.users import Role, User


class AuthService:
    """Everything about accounts that is a business action, not HTTP."""

    def __init__(self, session: Session) -> None:
        self._barbers = BarberRepository(session)
        self._customers = CustomerRepository(session)
        self._users = UserRepository(session)

    def register_customer(self, name: str, phone: str, email: str, password: str) -> User:
        """Create a customer and their account together.

        Raises:
            ValueError: If any data is invalid or the password is too short.
            IntegrityError: If the email is already used (→ 409 in the API).
        """
        validate_password(password)  # Check before creating anything
        customer = self._customers.add(Customer(name, phone, email))
        return self._users.add(
            User(
                email=customer.email,
                password_hash=hash_password(password),
                role=Role.CUSTOMER,
                customer_id=customer.id,
            )
        )

    def create_barber_account(self, barber_id: int, email: str, password: str) -> User:
        """Give an existing barber a login account. Only the owner may call this.

        Raises:
            ValueError: If the email is invalid or the password is too short.
            LookupError: If the barber doesn't exist (→ 404 in the API).
            IntegrityError: If the email is used or the barber already has
                an account (→ 409 in the API).
        """
        validate_password(password)
        if self._barbers.get(barber_id) is None:
            raise LookupError("Barber not found.")
        return self._users.add(
            User(
                email=email,
                password_hash=hash_password(password),
                role=Role.BARBER,
                barber_id=barber_id,
            )
        )

    def create_owner(self, email: str, password: str) -> User:
        """Create an owner account. Only used by the create_owner script."""
        validate_password(password)
        return self._users.add(
            User(email=email, password_hash=hash_password(password), role=Role.OWNER)
        )

    def authenticate(self, email: str, password: str) -> User | None:
        """Return the user if the email and password match an active account, else None."""
        user = self._users.get_by_email(email)
        if user is None:
            # Do the same slow hash check anyway, so a wrong email takes as long
            # as a wrong password. Otherwise timing would reveal which emails exist.
            verify_password(password, dummy_hash())
            return None
        if not verify_password(password, user.password_hash) or not user.is_active:
            return None
        return user
