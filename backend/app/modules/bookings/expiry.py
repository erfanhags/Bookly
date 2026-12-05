from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.bookings.models import Booking, BookingItem
from app.modules.payments.models import Payment


def expire_stale_bookings(db: Session) -> int:
    """
    Release time slots held by bookings that were never paid.

    A "pending" booking keeps its slot blocked (blocks_availability = True),
    so a customer who abandons checkout would hold it forever. This runs
    lazily from the read paths (availability, booking lists), so no
    scheduler is required. Returns the number of bookings expired.

    Rules:
    * unpaid / failed payment  -> expired after PENDING_BOOKING_TTL_MINUTES
    * payment started but never finished -> expired after
      ABANDONED_PAYMENT_TTL_MINUTES (its pending payments are marked failed)
    * paid bookings are never expired.
    """
    now = datetime.now(timezone.utc)

    unpaid_cutoff = now - timedelta(minutes=settings.pending_booking_ttl_minutes)
    abandoned_cutoff = now - timedelta(
        minutes=settings.abandoned_payment_ttl_minutes
    )

    unpaid_ids = db.scalars(
        select(Booking.id).where(
            Booking.status == "pending",
            Booking.payment_status.in_(("unpaid", "failed")),
            Booking.created_at < unpaid_cutoff,
        )
    ).all()

    abandoned_ids = db.scalars(
        select(Booking.id).where(
            Booking.status == "pending",
            Booking.payment_status == "pending",
            Booking.updated_at < abandoned_cutoff,
        )
    ).all()

    all_ids = list(unpaid_ids) + list(abandoned_ids)

    if not all_ids:
        return 0

    if abandoned_ids:
        db.execute(
            update(Payment)
            .where(
                Payment.booking_id.in_(abandoned_ids),
                Payment.status == "pending",
            )
            .values(
                status="failed",
                failure_reason="Booking expired before payment completed",
            )
        )

    db.execute(
        update(BookingItem)
        .where(BookingItem.booking_id.in_(all_ids))
        .values(blocks_availability=False)
    )

    db.execute(
        update(Booking)
        .where(Booking.id.in_(all_ids))
        .values(status="expired")
    )

    db.commit()

    return len(all_ids)
