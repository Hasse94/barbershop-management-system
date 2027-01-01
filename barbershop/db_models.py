"""Database tables: how the domain classes are stored in PostgreSQL.

These classes only describe tables. The business rules stay in the domain
classes (Barber, Service, Appointment, ...). Repositories, added later,
convert between the two.
"""

from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    Numeric,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from barbershop.appointment import AppointmentStatus
from barbershop.users import Role

# Gives every constraint and index a predictable name, e.g. "ck_services_price_not_negative".
# Clear names make database errors and migrations much easier to read.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# The allowed status values, taken from the domain Enum so the two can never disagree.
STATUS_VALUES = ", ".join(f"'{status.value}'" for status in AppointmentStatus)
ROLE_VALUES = ", ".join(f"'{role.value}'" for role in Role)
# The rule against double booking. The API looks for this name to give a clear message.
NO_OVERLAP = "ex_appointments_no_overlap"


class Base(DeclarativeBase):
    """Parent class of all tables. Alembic reads Base.metadata to know the full schema."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class BarberRow(Base):
    """One row per barber."""

    __tablename__ = "barbers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(20))
    is_active: Mapped[bool] = mapped_column(default=True, server_default=text("true"))


class CustomerRow(Base):
    """One row per customer. Only the data needed to contact them (GDPR)."""

    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(20))
    email: Mapped[str] = mapped_column(String(254), unique=True)


class ServiceRow(Base):
    """One row per service in the catalogue."""

    __tablename__ = "services"
    __table_args__ = (
        CheckConstraint("price >= 0", name="price_not_negative"),
        CheckConstraint("duration_minutes > 0", name="duration_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    duration_minutes: Mapped[int]
    is_active: Mapped[bool] = mapped_column(default=True, server_default=text("true"))


class AppointmentRow(Base):
    """One row per appointment. Its services are stored in appointment_items."""

    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint(f"status IN ({STATUS_VALUES})", name="status_valid"),
        CheckConstraint("tip >= 0", name="tip_not_negative"),
        # Makes "this barber's appointments" fast, e.g. for the double-booking check.
        Index("ix_appointments_barber_id_start_time", "barber_id", "start_time"),
        # Refuses two scheduled appointments for the same barber (=) whose times overlap (&&).
        ExcludeConstraint(
            ("barber_id", "="),
            (func.tstzrange(text("start_time"), text("end_time")), "&&"),
            where=text("status = 'scheduled'"),
            using="gist",
            name=NO_OVERLAP,
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"))
    barber_id: Mapped[int] = mapped_column(ForeignKey("barbers.id"))
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    # Stored (not only calculated), so the database can compare appointment times.
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20))
    tip: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("0"), server_default=text("0"))

    # Lets Python reach the items through appointment.items.
    # delete-orphan: items are removed together with their appointment.
    items: Mapped[list["AppointmentItemRow"]] = relationship(
        back_populates="appointment",
        cascade="all, delete-orphan",
    )


class AppointmentItemRow(Base):
    """One row per service inside an appointment: a snapshot of price and duration."""

    __tablename__ = "appointment_items"
    __table_args__ = (
        CheckConstraint("price >= 0", name="price_not_negative"),
        CheckConstraint("duration_minutes > 0", name="duration_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    appointment_id: Mapped[int] = mapped_column(ForeignKey("appointments.id", ondelete="CASCADE"))
    service_id: Mapped[int] = mapped_column(ForeignKey("services.id"))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    duration_minutes: Mapped[int]

    appointment: Mapped["AppointmentRow"] = relationship(back_populates="items")


class UserRow(Base):
    """One row per login account. The password is stored only as a hash."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(f"role IN ({ROLE_VALUES})", name="role_valid"),
        # Each role must have exactly the right link, enforced by the database too.
        CheckConstraint(
            "(role = 'owner' AND barber_id IS NULL AND customer_id IS NULL)"
            " OR (role = 'barber' AND barber_id IS NOT NULL AND customer_id IS NULL)"
            " OR (role = 'customer' AND customer_id IS NOT NULL AND barber_id IS NULL)",
            name="role_link_valid",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(20))
    barber_id: Mapped[int | None] = mapped_column(ForeignKey("barbers.id"), unique=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), unique=True)
    is_active: Mapped[bool] = mapped_column(default=True, server_default=text("true"))


class WorkingHoursRow(Base):
    """One row per barber and weekday they work. A missing weekday is a day off."""

    __tablename__ = "working_hours"
    __table_args__ = (
        UniqueConstraint("barber_id", "weekday"),  # One shift per weekday
        CheckConstraint("weekday BETWEEN 0 AND 6", name="weekday_valid"),
        CheckConstraint("end_time > start_time", name="shift_valid"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    barber_id: Mapped[int] = mapped_column(ForeignKey("barbers.id"))
    weekday: Mapped[int]
    start_time: Mapped[time]  # Local shop time, no time zone
    end_time: Mapped[time]


class TimeOffRow(Base):
    """One row per date a barber doesn't work: vacation, sick day."""

    __tablename__ = "time_off"
    __table_args__ = (UniqueConstraint("barber_id", "date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    barber_id: Mapped[int] = mapped_column(ForeignKey("barbers.id"))
    date: Mapped[date]
