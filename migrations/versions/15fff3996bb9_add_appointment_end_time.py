"""add appointment end time

Revision ID: 15fff3996bb9
Revises: a79d6a818fb8
Create Date: 2026-12-30 21:36:29.451908

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '15fff3996bb9'
down_revision: Union[str, Sequence[str], None] = 'a79d6a818fb8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add appointments.end_time and fill it in for the existing rows."""
    # 1. Add the column, allowing empty: existing rows have no value yet.
    op.add_column("appointments", sa.Column("end_time", sa.DateTime(timezone=True), nullable=True))

    # 2. Work it out for every appointment: start + the minutes of its services.
    op.execute(
        """
        UPDATE appointments
        SET end_time = start_time + make_interval(mins => (
            SELECT COALESCE(SUM(duration_minutes), 0)::int
            FROM appointment_items
            WHERE appointment_items.appointment_id = appointments.id
        ))
        """
    )

    # 3. Every row has a value now, so the column can be required.
    op.alter_column("appointments", "end_time", nullable=False)


def downgrade() -> None:
    """Remove the column again."""
    op.drop_column("appointments", "end_time")
