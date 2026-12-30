"""prevent double booking

Revision ID: ae68ce16afcb
Revises: 15fff3996bb9
Create Date: 2026-12-30 22:17:53.670220

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ae68ce16afcb'
down_revision: Union[str, Sequence[str], None] = '15fff3996bb9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Refuse two scheduled appointments for the same barber at overlapping times."""
    # This extension lets one rule combine "same barber" (=) with "times overlap" (&&).
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute(
        """
        ALTER TABLE appointments
        ADD CONSTRAINT ex_appointments_no_overlap
        EXCLUDE USING gist (barber_id WITH =, tstzrange(start_time, end_time) WITH &&)
        WHERE (status = 'scheduled')
        """
    )


def downgrade() -> None:
    """Remove the rule. The extension stays: it does no harm."""
    op.drop_constraint("ex_appointments_no_overlap", "appointments")
