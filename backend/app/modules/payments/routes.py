from datetime import datetime, timezone
from urllib.parse import urlencode
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.modules.auth.routes import get_current_user
from app.modules.bookings.models import Booking
from app.modules.notifications.service import create_notification
from app.modules.payments.models import Payment
from app.modules.payments.providers.base import PaymentRequest
from app.modules.payments.providers.zibal import (
    ZibalGateway,
    ZibalError,
)
from app.modules.payments.schemas import (
    PaymentCreate,
    PaymentResponse,
    PaymentStartResponse,
    PaymentListItem,
)
from app.modules.users.models import User


router = APIRouter(
    prefix="/payments",
    tags=["Payments"],
)


def frontend_result_url(result: str, booking_id: UUID) -> str:
    base_url = settings.bookly_frontend_url

    query = urlencode({
        "status": result,
        "booking_id": str(booking_id),
    })

    separator = "&" if "?" in base_url else "?"
    return f"{base_url}{separator}{query}"


@router.post(
    "",
    response_model=PaymentStartResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_payment(
    payload: PaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    callback_url = settings.bookly_payment_callback_url.strip()

    if not callback_url.startswith("https://"):
        raise HTTPException(
            status_code=503,
            detail="A public HTTPS payment callback URL is required",
        )

    # Lock the booking row so two concurrent requests for the same booking
    # cannot both create a payment.
    booking = db.scalar(
        select(Booking)
        .where(
            Booking.id == payload.booking_id,
            Booking.customer_user_id == current_user.id,
        )
        .with_for_update()
    )

    if not booking:
        raise HTTPException(
            status_code=404,
            detail="Booking not found",
        )

    if booking.status in ("cancelled", "completed", "expired"):
        raise HTTPException(
            status_code=409,
            detail="This booking cannot be paid",
        )

    if booking.payment_status == "paid":
        raise HTTPException(
            status_code=409,
            detail="This booking is already paid",
        )

    existing = db.scalar(
        select(Payment).where(
            Payment.idempotency_key == payload.idempotency_key
        )
    )

    if existing:
        if existing.booking_id != booking.id:
            raise HTTPException(
                status_code=409,
                detail="Idempotency key already used",
            )

        if existing.status == "pending" and existing.authority:
            return PaymentStartResponse(
                **PaymentResponse.model_validate(existing).model_dump(),
                payment_url=f"https://gateway.zibal.ir/start/{existing.authority}",
            )

        if existing.status == "succeeded":
            raise HTTPException(
                status_code=409,
                detail="Payment is already completed",
            )

        raise HTTPException(
            status_code=409,
            detail="This payment request cannot be reused",
        )

    existing_pending = db.scalar(
        select(Payment).where(
            Payment.booking_id == booking.id,
            Payment.status == "pending",
        )
    )

    if existing_pending:
        if existing_pending.authority:
            return PaymentStartResponse(
                **PaymentResponse.model_validate(existing_pending).model_dump(),
                payment_url=(
                    "https://gateway.zibal.ir/start/"
                    f"{existing_pending.authority}"
                ),
            )

        raise HTTPException(
            status_code=409,
            detail="A payment request is already being processed",
        )

    try:
        gateway = ZibalGateway()
    except ZibalError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc

    payment = Payment(
        booking_id=booking.id,
        amount=booking.total_amount,
        currency=booking.currency,
        status="pending",
        provider="zibal",
        idempotency_key=payload.idempotency_key,
    )

    db.add(payment)
    booking.payment_status = "pending"

    try:
        db.commit()
        db.refresh(payment)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Payment request conflicts with another request",
        )

    try:
        session = gateway.create_payment(
            request=PaymentRequest(
                amount=payment.amount,
                description=f"Bookly booking {booking.booking_code}",
                callback_url=callback_url,
                metadata={
                    "order_id": str(booking.id),
                    "mobile": booking.customer_phone,
                },
            )
        )

        payment.authority = session.authority
        db.commit()
        db.refresh(payment)

    except Exception as exc:
        db.rollback()

        failed_payment = db.get(Payment, payment.id)
        failed_booking = db.get(Booking, booking.id)

        if failed_payment and failed_payment.status == "pending":
            failed_payment.status = "failed"
            failed_payment.failure_reason = str(exc)[:500]

        if failed_booking and failed_booking.payment_status == "pending":
            failed_booking.payment_status = "failed"

        db.commit()

        raise HTTPException(
            status_code=502,
            detail="Could not create payment with Zibal",
        ) from exc

    return PaymentStartResponse(
        **PaymentResponse.model_validate(payment).model_dump(),
        payment_url=session.payment_url,
    )


@router.get(
    "/zibal/callback",
    include_in_schema=True,
)
def zibal_callback(
    track_id: int = Query(alias="trackId"),
    success: str = Query(default="0"),
    db: Session = Depends(get_db),
):
    # FOR UPDATE: if the gateway calls back twice (retry / user refresh), the
    # second request waits here, then sees the final status and cannot turn a
    # successful payment into a failed one.
    payment = db.scalar(
        select(Payment)
        .where(
            Payment.authority == str(track_id),
            Payment.provider == "zibal",
        )
        .with_for_update()
    )

    if not payment:
        raise HTTPException(
            status_code=404,
            detail="Payment not found",
        )

    if payment.status == "succeeded":
        return RedirectResponse(
            frontend_result_url("success", payment.booking_id),
            status_code=303,
        )

    if payment.status != "pending":
        return RedirectResponse(
            frontend_result_url("failed", payment.booking_id),
            status_code=303,
        )

    if success != "1":
        payment.status = "cancelled"
        payment.failure_reason = "Customer cancelled or payment failed"
        booking = db.get(Booking, payment.booking_id)

        if booking and booking.payment_status == "pending":
            booking.payment_status = "failed"

        db.commit()

        return RedirectResponse(
            frontend_result_url("failed", payment.booking_id),
            status_code=303,
        )

    try:
        gateway = ZibalGateway()
        verification = gateway.verify_payment(
            authority=str(track_id),
            amount=payment.amount,
        )
    except ZibalError:
        # Leave the payment pending: the callback can be retried.
        db.rollback()
        return RedirectResponse(
            frontend_result_url("pending", payment.booking_id),
            status_code=303,
        )

    if not verification.success:
        payment.status = "failed"
        payment.failure_reason = (
            verification.message or "Zibal verification failed"
        )[:500]

        booking = db.get(Booking, payment.booking_id)

        if booking and booking.payment_status == "pending":
            booking.payment_status = "failed"

        db.commit()

        return RedirectResponse(
            frontend_result_url("failed", payment.booking_id),
            status_code=303,
        )

    booking = db.get(Booking, payment.booking_id)

    if not booking:
        db.rollback()
        raise HTTPException(
            status_code=404,
            detail="Booking not found",
        )

    payment.status = "succeeded"
    payment.provider_reference = verification.reference_id
    payment.paid_at = datetime.now(timezone.utc)

    booking.payment_status = "paid"

    # Notify the customer here (on confirmed payment), in the same
    # transaction as the status change.
    if booking.customer_user_id:
        create_notification(
            db=db,
            user_id=booking.customer_user_id,
            title="پرداخت موفق",
            message=f"پرداخت رزرو {booking.booking_code} با موفقیت تأیید شد.",
            notification_type="payment_success",
            booking_id=booking.id,
        )

    db.commit()

    return RedirectResponse(
        frontend_result_url("success", payment.booking_id),
        status_code=303,
    )


@router.get(
    "/my",
    response_model=list[PaymentListItem],
)
def get_my_payments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payments = db.scalars(
        select(Payment)
        .join(Booking, Booking.id == Payment.booking_id)
        .where(Booking.customer_user_id == current_user.id)
        .order_by(Payment.created_at.desc())
    ).all()

    return payments


@router.get(
    "/{payment_id}",
    response_model=PaymentResponse,
)
def get_payment(
    payment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payment = db.scalar(
        select(Payment)
        .join(Booking, Booking.id == Payment.booking_id)
        .where(
            Payment.id == payment_id,
            Booking.customer_user_id == current_user.id,
        )
    )

    if not payment:
        raise HTTPException(
            status_code=404,
            detail="Payment not found",
        )

    return payment
