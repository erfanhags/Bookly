"""remove duplicate working hours and forbid exact duplicates

Earlier versions of the app inserted a new row every time working hours were
saved, so the same interval could exist many times. This keeps one copy of
each exact duplicate and adds unique constraints.

NOTE: rows that overlap but are not identical (e.g. 09-21 and later 10-20 for
the same day) are NOT touched. After upgrading, save the working hours once
from the dashboard (it now replaces them in one step) to clean those up.

Revision ID: c3f1a9d27b54
Revises: 29314c3573a3
Create Date: 2026-12-04 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'c3f1a9d27b54'
down_revision: Union[str, Sequence[str], None] = '29314c3573a3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        DELETE FROM branch_working_hours a
        USING branch_working_hours b
        WHERE a.id > b.id
          AND a.branch_id = b.branch_id
          AND a.weekday = b.weekday
          AND a.start_time = b.start_time
          AND a.end_time = b.end_time
        """
    )

    op.execute(
        """
        DELETE FROM employee_working_hours a
        USING employee_working_hours b
        WHERE a.id > b.id
          AND a.employee_id = b.employee_id
          AND a.branch_id = b.branch_id
          AND a.weekday = b.weekday
          AND a.start_time = b.start_time
          AND a.end_time = b.end_time
        """
    )

    op.create_unique_constraint(
        'uq_branch_hours_interval',
        'branch_working_hours',
        ['branch_id', 'weekday', 'start_time', 'end_time'],
    )

    op.create_unique_constraint(
        'uq_employee_hours_interval',
        'employee_working_hours',
        ['employee_id', 'branch_id', 'weekday', 'start_time', 'end_time'],
    )


def downgrade() -> None:
    op.drop_constraint(
        'uq_employee_hours_interval',
        'employee_working_hours',
        type_='unique',
    )

    op.drop_constraint(
        'uq_branch_hours_interval',
        'branch_working_hours',
        type_='unique',
    )
