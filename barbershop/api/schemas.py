"""Pydantic schemas: the shape of the JSON that goes in and out of the API.

These describe the API's "menu": what a client may send and what it gets back.
They are separate from the domain classes, so the API can change shape
without touching the business rules.
"""

from pydantic import BaseModel, ConfigDict


class BarberCreate(BaseModel):
    """What a client sends to create a barber."""

    name: str
    phone: str


class BarberRead(BaseModel):
    """What the API sends back for a barber."""

    model_config = ConfigDict(from_attributes=True)  # Can be built from a Barber object

    id: int
    name: str
    phone: str
    is_active: bool
