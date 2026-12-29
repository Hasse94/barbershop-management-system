"""Earnings reports: totals that the database adds up.

PostgreSQL does the adding (SUM and GROUP BY), so years of appointments are
never loaded into Python.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from barbershop.appointment import AppointmentStatus
from barbershop.db_models import AppointmentItemRow, AppointmentRow, BarberRow
from barbershop.schedule import SHOP_TIMEZONE

MAX_PERIOD_DAYS = 366
ORE = Decimal("0.01")  # Money is always shown with two decimals


@dataclass(frozen=True)
class BarberEarnings:
    """What one barber earned in a period."""

    barber_id: int
    name: str
    completed_appointments: int
    service_revenue: Decimal
    tips: Decimal

    @property
    def total(self) -> Decimal:
        """Services and tips together."""
        return self.service_revenue + self.tips


def check_period(first_day: date, last_day: date) -> None:
    """Refuse a period that makes no sense or is too long. Both days are included.

    Raises:
        ValueError: If it ends before it starts, or is longer than 366 days.
    """
    if last_day < first_day:
        raise ValueError("The period must end on or after the day it starts.")
    if (last_day - first_day).days + 1 > MAX_PERIOD_DAYS:
        raise ValueError(f"The period can be at most {MAX_PERIOD_DAYS} days.")
    if last_day == date.max:
        raise ValueError("The end date is too far in the future.")


class ReportRepository:
    """Read-only queries for reports."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def earnings(
        self, first_day: date, last_day: date, barber_id: int | None = None
    ) -> list[BarberEarnings]:
        """Earnings per barber from completed appointments, in Stockholm dates.

        Args:
            first_day: First day of the period (included).
            last_day: Last day of the period (included).
            barber_id: Only this barber, or None for every barber.

        Raises:
            ValueError: If the period is not allowed (see check_period).
        """
        check_period(first_day, last_day)
        start = datetime.combine(first_day, time.min, SHOP_TIMEZONE)
        end = datetime.combine(last_day + timedelta(days=1), time.min, SHOP_TIMEZONE)

        # 1. One row per completed appointment, with its services added up.
        #    This must happen first: joining the items straight to the barbers
        #    would count the tip once for every service.
        visits = (
            select(
                AppointmentRow.barber_id,
                AppointmentRow.tip,
                func.sum(AppointmentItemRow.price).label("revenue"),
            )
            .join(AppointmentItemRow)
            .where(
                AppointmentRow.status == AppointmentStatus.COMPLETED.value,
                AppointmentRow.start_time >= start,
                AppointmentRow.start_time < end,
            )
            .group_by(AppointmentRow.id)
            .subquery()
        )

        # 2. Add up the visits per barber. The outer join keeps barbers who earned nothing.
        query = (
            select(
                BarberRow.id,
                BarberRow.name,
                func.count(visits.c.barber_id),
                func.coalesce(func.sum(visits.c.revenue), 0),
                func.coalesce(func.sum(visits.c.tip), 0),
            )
            .outerjoin(visits, visits.c.barber_id == BarberRow.id)
            .group_by(BarberRow.id)
            .order_by(BarberRow.id)
        )
        if barber_id is not None:
            query = query.where(BarberRow.id == barber_id)

        return [
            BarberEarnings(row_id, name, count, revenue.quantize(ORE), tips.quantize(ORE))
            for row_id, name, count, revenue, tips in self._session.execute(query)
        ]
