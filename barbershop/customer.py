"""Customer model: a person who books appointments at the barbershop."""

from barbershop.validators import validate_email, validate_name, validate_phone


class Customer:
    """A customer with a name and contact details.

    Contact details are private and can only be changed through
    update_contact(), so they are always validated. Only the data
    needed to contact the customer is stored (GDPR: data minimisation).
    """

    def __init__(self, name: str, phone: str, email: str) -> None:
        """Create a customer after checking that the data is valid.

        Raises:
            ValueError: If the name, phone number or email is not valid.
        """
        self.name = validate_name(name, "Customer name")
        self._phone = validate_phone(phone)
        self._email = validate_email(email)
        self.id: int | None = None  # Set by the repository once the customer is saved

    @property
    def phone(self) -> str:
        """The customer's phone number. Read-only from outside the class."""
        return self._phone

    @property
    def email(self) -> str:
        """The customer's email address. Read-only from outside the class."""
        return self._email

    def update_contact(self, phone: str | None = None, email: str | None = None) -> None:
        """Update the phone number, the email, or both.

        Both values are validated before anything is saved. If one of
        them is invalid, nothing changes (all-or-nothing).

        Args:
            phone: The new phone number, or None to keep the current one.
            email: The new email address, or None to keep the current one.

        Raises:
            ValueError: If a new value is not valid.
        """
        # Validate everything first...
        new_phone = validate_phone(phone) if phone is not None else self._phone
        new_email = validate_email(email) if email is not None else self._email

        # ...then save, so a bad email can't leave a half-updated customer.
        self._phone = new_phone
        self._email = new_email
