"""Pydantic schemas: the shape of the JSON that goes in and out of the API.

These describe the API's "menu": what a client may send and what it gets back.
They are separate from the domain classes, so the API can change shape
without touching the business rules.
"""

from datetime import date, datetime, time
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from barbershop.appointment import Appointment, AppointmentStatus
from barbershop.users import Role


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


class AppointmentCreate(BaseModel):
    """What a client sends to book an appointment."""

    customer_id: int | None = None  # Owner only: customers always book for themselves
    barber_id: int
    service_ids: list[int]
    start_time: datetime  # ISO format with time zone, e.g. "2030-01-15T10:00:00+01:00"


class AppointmentCompletion(BaseModel):
    """Optional tip when completing an appointment."""

    tip: Decimal = Decimal("0")


class AppointmentItemRead(BaseModel):
    """One service inside an appointment, with its booking-time price."""

    service_id: int
    service_name: str
    price: Decimal
    duration_minutes: int


class AppointmentRead(BaseModel):
    """What the API sends back for an appointment.

    Only the customer's id is included, not their name or contact details:
    whoever reads appointments doesn't automatically need personal data.
    """

    id: int
    customer_id: int
    barber_id: int
    start_time: datetime
    end_time: datetime
    status: AppointmentStatus
    tip: Decimal
    total_price: Decimal
    total_duration: int
    items: list[AppointmentItemRead]

    @classmethod
    def from_domain(cls, appointment: Appointment) -> "AppointmentRead":
        """Build the response from a domain Appointment."""
        return cls(
            id=appointment.id,
            customer_id=appointment.customer.id,
            barber_id=appointment.barber.id,
            start_time=appointment.start_time,
            end_time=appointment.end_time,
            status=appointment.status,
            tip=appointment.tip,
            total_price=appointment.total_price,
            total_duration=appointment.total_duration,
            items=[
                AppointmentItemRead(
                    service_id=item.service.id,
                    service_name=item.service.name,
                    price=item.price,
                    duration_minutes=item.duration_minutes,
                )
                for item in appointment.items
            ],
        )


class RegisterRequest(BaseModel):
    """What a new customer sends to create an account."""

    name: str
    phone: str
    email: str
    password: str


class BarberAccountCreate(BaseModel):
    """What the owner sends to give an existing barber a login account."""

    barber_id: int
    email: str
    password: str


class TokenResponse(BaseModel):
    """The login answer: a token to send as 'Authorization: Bearer <token>'."""

    access_token: str
    token_type: str = "bearer"


class UserRead(BaseModel):
    """An account, as the API shows it. The password hash is never included."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    role: Role
    barber_id: int | None
    customer_id: int | None


class WorkingHoursItem(BaseModel):
    """One weekday's shift. weekday: 0 = Monday … 6 = Sunday. Times are Stockholm time."""

    model_config = ConfigDict(from_attributes=True)

    weekday: int
    start_time: time  # e.g. "09:00"
    end_time: time


class TimeOffCreate(BaseModel):
    """A date the barber doesn't work."""

    day: date  # e.g. "2030-07-01". Not named "date": that would hide the date type


class ScheduleRead(BaseModel):
    """A barber's week and days off."""

    barber_id: int
    working_hours: list[WorkingHoursItem]
    time_off: list[date]


class AvailabilityRead(BaseModel):
    """The free start times for a booking with one barber on one day."""

    barber_id: int
    day: date = Field(serialization_alias="date")  # Sent as "date" in the JSON
    duration_minutes: int
    free_start_times: list[datetime]


class BarberPublic(BaseModel):
    """What anyone may see about a barber: no phone number and no days off."""

    id: int
    name: str
    working_hours: list[WorkingHoursItem]


class EarningsTotals(BaseModel):
    """Money earned, with services and tips kept apart."""

    model_config = ConfigDict(from_attributes=True)

    completed_appointments: int
    service_revenue: Decimal
    tips: Decimal
    total: Decimal


class BarberEarningsRead(EarningsTotals):
    """One barber's row in the earnings report."""

    barber_id: int
    name: str


class EarningsReport(BaseModel):
    """Earnings per barber for a period, and the sum of the rows."""

    first_day: date = Field(serialization_alias="from")  # Sent as "from" in the JSON
    last_day: date = Field(serialization_alias="to")
    barbers: list[BarberEarningsRead]
    total: EarningsTotals
