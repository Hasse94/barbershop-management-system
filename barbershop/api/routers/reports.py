"""Report endpoints: /reports

The owner sees every barber, a barber only themself, and customers nothing.
"""

from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Query

from barbershop.api.dependencies import SessionDep
from barbershop.api.permissions import OwnerOrBarberDep
from barbershop.api.schemas import BarberEarningsRead, EarningsReport, EarningsTotals
from barbershop.reports import ReportRepository
from barbershop.users import Role

router = APIRouter(prefix="/reports", tags=["reports"])


def _sum_rows(rows: list[BarberEarningsRead]) -> EarningsTotals:
    """Add up the rows, so the total always matches what is shown."""
    zero = Decimal("0.00")
    return EarningsTotals(
        completed_appointments=sum(row.completed_appointments for row in rows),
        service_revenue=sum((row.service_revenue for row in rows), zero),
        tips=sum((row.tips for row in rows), zero),
        total=sum((row.total for row in rows), zero),
    )


@router.get("/earnings", response_model=EarningsReport)
def get_earnings(
    first_day: Annotated[date, Query(alias="from")],
    last_day: Annotated[date, Query(alias="to")],
    session: SessionDep,
    user: OwnerOrBarberDep,
) -> EarningsReport:
    """Earnings from completed appointments. Both dates are included.

    Example: /reports/earnings?from=2030-01-01&to=2030-01-31
    """
    # A barber is always limited to their own row. There is no parameter to change that.
    only_barber = user.barber_id if user.role is Role.BARBER else None
    rows = [
        BarberEarningsRead.model_validate(row)
        for row in ReportRepository(session).earnings(first_day, last_day, only_barber)
    ]
    return EarningsReport(
        first_day=first_day, last_day=last_day, barbers=rows, total=_sum_rows(rows)
    )
