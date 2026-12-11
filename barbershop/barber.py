"""Barber model: a person who works at the barbershop."""

from barbershop.validators import validate_name, validate_phone


class Barber:
    """A barber with a name and a phone number.

    Barbers are never deleted. When a barber leaves, they are deactivated
    (soft delete), so their past appointments and earnings stay intact.
    """

    def __init__(self, name: str, phone: str) -> None:
        """Create a barber after checking that the data is valid.

        Args:
            name: The barber's name. Cannot be empty.
            phone: The barber's phone number, e.g. "073-111 11 11".

        Raises:
            ValueError: If the name is empty or the phone number is not valid.
        """
        # Validate and clean in one step: each validator returns the cleaned value.
        self.name = validate_name(name, "Barber name")
        self.phone = validate_phone(phone)
        self._is_active = True  # Private: only changed through activate()/deactivate()
        self.id: int | None = None  # Set by the repository once the barber is saved

    @property
    def is_active(self) -> bool:
        """Whether the barber is currently working and can take bookings."""
        return self._is_active

    def deactivate(self) -> None:
        """Mark the barber as no longer working (soft delete)."""
        self._is_active = False

    def activate(self) -> None:
        """Mark the barber as working again, e.g. after coming back."""
        self._is_active = True
