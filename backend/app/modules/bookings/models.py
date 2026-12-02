
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    Boolean,
    Integer,
    BigInteger,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Index,
    text,
    column,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import ExcludeConstraint

from app.core.database import Base


class Booking(Base):
    __tablename__ = "bookings"

    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'confirmed', 'cancelled', 'completed', 'expired')",
            name="ck_bookings_status"
        ),
        CheckConstraint(
            "payment_status IN ('unpaid', 'pending', 'paid', 'failed', 'refunded')",
            name="ck_bookings_payment_status"
        ),
        Index("ix_bookings_branch_created", "branch_id", "created_at"),
        Index("ix_bookings_customer", "customer_user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    booking_code: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
        index=True
    )

    branch_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("branches.id", ondelete="RESTRICT"),
        nullable=False
    )

    customer_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    customer_name: Mapped[str] = mapped_column(
        String(120),
        nullable=False
    )

    customer_phone: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    customer_email: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )

    payment_status: Mapped[str] = mapped_column(
        String(20),
        default="unpaid",
        nullable=False
    )

    total_amount: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        default="IRR",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )


class BookingItem(Base):
    __tablename__ = "booking_items"

    __table_args__ = (
        CheckConstraint(
            "ends_at > starts_at",
            name="ck_booking_items_time_range"
        ),
        CheckConstraint(
            "duration_minutes > 0",
            name="ck_booking_items_duration"
        ),
        CheckConstraint(
            "price_amount >= 0",
            name="ck_booking_items_price"
        ),
        ExcludeConstraint(
            ("employee_id", "="),
            (
                func.tstzrange(
                    column("starts_at"),
                    column("ends_at"),
                    "[)"
                ),
                "&&"
            ),
            using="gist",
            where=text("blocks_availability IS TRUE"),
            name="ex_booking_items_employee_time"
        ),
        Index("ix_booking_items_booking", "booking_id"),
        Index("ix_booking_items_employee_period", "employee_id", "starts_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True,
        default=uuid.uuid4
    )

    booking_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("bookings.id", ondelete="CASCADE"),
        nullable=False
    )

    service_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("services.id", ondelete="RESTRICT"),
        nullable=False
    )

    employee_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("employees.id", ondelete="RESTRICT"),
        nullable=False
    )

    starts_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    ends_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    duration_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    price_amount: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False
    )

    blocks_availability: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
