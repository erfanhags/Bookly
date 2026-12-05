
import uuid
from datetime import time, datetime, timezone

from sqlalchemy import (
    String,
    Time,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class BranchWorkingHours(Base):
    __tablename__ = "branch_working_hours"

    __table_args__ = (
        CheckConstraint(
            "weekday BETWEEN 0 AND 6",
            name="ck_branch_hours_weekday"
        ),
        CheckConstraint(
            "end_time > start_time",
            name="ck_branch_hours_time_range"
        ),
        Index(
            "ix_branch_hours_branch_weekday",
            "branch_id",
            "weekday"
        ),
        # Several non-overlapping intervals per day are allowed (split shifts),
        # but the exact same interval cannot be stored twice.
        UniqueConstraint(
            "branch_id",
            "weekday",
            "start_time",
            "end_time",
            name="uq_branch_hours_interval"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    branch_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("branches.id", ondelete="CASCADE"),
        nullable=False
    )

    # Saturday = 0 ... Thursday = 5, Friday = 6 (same as the frontend).
    # Convert from a date with app.modules.bookings.availability.to_app_weekday().
    weekday: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    start_time: Mapped[time] = mapped_column(
        Time,
        nullable=False
    )

    end_time: Mapped[time] = mapped_column(
        Time,
        nullable=False
    )


class EmployeeWorkingHours(Base):
    __tablename__ = "employee_working_hours"

    __table_args__ = (
        CheckConstraint(
            "weekday BETWEEN 0 AND 6",
            name="ck_employee_hours_weekday"
        ),
        CheckConstraint(
            "end_time > start_time",
            name="ck_employee_hours_time_range"
        ),
        Index(
            "ix_employee_hours_employee_branch_day",
            "employee_id",
            "branch_id",
            "weekday"
        ),
        UniqueConstraint(
            "employee_id",
            "branch_id",
            "weekday",
            "start_time",
            "end_time",
            name="uq_employee_hours_interval"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    employee_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False
    )

    branch_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("branches.id", ondelete="CASCADE"),
        nullable=False
    )

    weekday: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    start_time: Mapped[time] = mapped_column(
        Time,
        nullable=False
    )

    end_time: Mapped[time] = mapped_column(
        Time,
        nullable=False
    )


class TimeOff(Base):
    __tablename__ = "time_off"

    __table_args__ = (
        CheckConstraint(
            "ends_at > starts_at",
            name="ck_time_off_range"
        ),
        Index(
            "ix_time_off_employee_period",
            "employee_id",
            "starts_at",
            "ends_at"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    employee_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("employees.id", ondelete="CASCADE"),
        nullable=False
    )

    # NULL means unavailable at all branches
    branch_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("branches.id", ondelete="CASCADE"),
        nullable=True
    )

    starts_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    ends_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    reason: Mapped[str | None] = mapped_column(
    String(255),
    nullable=True
)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
