"""Shared validation rules used by several domain classes."""


def validate_name(name: str, field: str = "Name") -> str:
    """Check that a name is not empty and return it without extra spaces.

    Args:
        name: The text to check.
        field: What the name is called, used in the error message.

    Raises:
        ValueError: If the name is empty or only spaces.
    """
    if not name or not name.strip():
        raise ValueError(f"{field} cannot be empty.")
    return name.strip()


def validate_phone(phone: str) -> str:
    """Check that a phone number looks valid and return it cleaned.

    Spaces and dashes are removed. A leading + is allowed.
    The rest must be 7–15 digits.

    Raises:
        ValueError: If the phone number is not valid.
    """
    cleaned = phone.replace(" ", "").replace("-", "")
    digits = cleaned.removeprefix("+")
    if not digits.isdigit() or not 7 <= len(digits) <= 15:
        raise ValueError("Phone number is not valid.")
    return cleaned

def validate_email(email: str) -> str:
    """Check that an email address looks valid and return it cleaned.

    Spaces around it are removed and it is lowercased, so
    "Sara@Example.com " and "sara@example.com" count as the same address.

    This is a basic format check. Real verification (sending a
    confirmation email) comes later with the API.

    Raises:
        ValueError: If the email address is not valid.
    """
    cleaned = email.strip().lower()
    local, at_sign, domain = cleaned.partition("@")  # Split at the first @

    if (
        not at_sign                # No @ at all
        or not local               # Nothing before the @
        or "@" in domain           # More than one @
        or " " in cleaned          # Spaces inside the address
        or "." not in domain       # Domain needs a dot, e.g. example.com
        or domain.startswith(".")
        or domain.endswith(".")
    ):
        raise ValueError("Email address is not valid.")
    return cleaned
