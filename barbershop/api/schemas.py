"""Pydantic schemas: the shape of the JSON that goes in and out of the API.

These describe the API's "menu": what a client may send and what it gets back.
They are separate from the domain classes, so the API can change shape
without touching the business rules.
"""

from decimal import Decimal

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


class CustomerCreate(BaseModel):
    """What a client sends to register a customer."""

    name: str
    phone: str
    email: str


class CustomerContactUpdate(BaseModel):
    """A partial update: send only the fields that should change."""

    phone: str | None = None
    email: str | None = None


class CustomerRead(BaseModel):
    """What the API sends back for a customer."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    phone: str
    email: str


class ServiceCreate(BaseModel):
    """What a client sends to add a service to the catalogue."""

    name: str
    price: Decimal
    duration_minutes: int


class ServicePriceUpdate(BaseModel):
    """A new price for a service."""

    price: Decimal


class ServiceRead(BaseModel):
    """What the API sends back for a service."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: Decimal
    duration_minutes: int
    is_active: bool
