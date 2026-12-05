from datetime import datetime, timezone
from uuid import UUID
from secrets import token_hex
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.security import decode_access_token
from app.modules.users.models import User
from app.modules.businesses.models import Business
from app.modules.memberships.models import BusinessMembership
from app.modules.branches.models import Branch
from app.modules.services.models import Service
from app.modules.employees.models import Employee
from app.modules.bookings.models import Booking, BookingItem
from app.modules.bookings.availability import get_available_slots
from app.modules.bookings.expiry import expire_stale_bookings

router = APIRouter(tags=["Booking Management"])
bearer = HTTPBearer()


class BookingCreate(BaseModel):
    branch_id: UUID
    service_id: UUID
    employee_id: UUID
    starts_at: datetime
    customer_name: str = Field(min_length=2, max_length=120)
    customer_phone: str = Field(min_length=8, max_length=20)
    customer_email: str | None = None


class BookingStatusUpdate(BaseModel):
    status: str = Field(pattern="^(confirmed|cancelled|completed)$")


def current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
):
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = UUID(str(payload.get("sub")))
    except Exception:
        raise HTTPException(401, "Invalid or expired token")

    user = db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(401, "User is not active")
    return user


def require_business(db: Session, user: User):
    membership = db.scalar(
        select(BusinessMembership).where(
            BusinessMembership.user_id == user.id
        )
    )
    if not membership:
        raise HTTPException(403, "Business access required")

    business = db.get(Business, membership.business_id)
    if not business:
        raise HTTPException(404, "Business not found")

    return business


def booking_payload(booking: Booking, item: BookingItem):
    return {
        "id": str(booking.id),
        "booking_code": booking.booking_code,
        "branch_id": str(booking.branch_id),
        "customer_name": booking.customer_name,
        "customer_phone": booking.customer_phone,
        "customer_email": booking.customer_email,
        "status": booking.status,
        "payment_status": booking.payment_status,
        "total_amount": booking.total_amount,
        "currency": booking.currency,
        "created_at": booking.created_at.isoformat(),
        "item": {
            "id": str(item.id),
            "service_id": str(item.service_id),
            "employee_id": str(item.employee_id),
            "starts_at": item.starts_at.isoformat(),
            "ends_at": item.ends_at.isoformat(),
            "duration_minutes": item.duration_minutes,
            "price_amount": item.price_amount,
            "currency": item.currency,
        },
    }


@router.post("/bookings", status_code=201)
def create_booking(
    data: BookingCreate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    if data.starts_at.tzinfo is None:
        raise HTTPException(422, "starts_at must include timezone")

    branch = db.get(Branch, data.branch_id)
    service = db.get(Service, data.service_id)
    employee = db.get(Employee, data.employee_id)

    if not branch or not branch.is_active:
        raise HTTPException(404, "Branch not found or inactive")

    if not service or not service.is_active:
        raise HTTPException(404, "Service not found or inactive")

    if (
        not employee
        or not employee.is_active
        or employee.business_id != branch.business_id
    ):
        raise HTTPException(404, "Employee not found or inactive")

    try:
        branch_tz = ZoneInfo(branch.timezone or "Asia/Tehran")
    except (ZoneInfoNotFoundError, ValueError):
        raise HTTPException(400, "This branch has an invalid timezone")

    local_date = data.starts_at.astimezone(branch_tz).date()

    requested_start = data.starts_at.astimezone(timezone.utc)

    try:
        slots = get_available_slots(
            db=db,
            branch_id=branch.id,
            service_id=service.id,
            target_date=local_date,
            employee_id=employee.id,
        )
    except ValueError as exc:
        # e.g. business not active, service not offered at this branch
        raise HTTPException(400, str(exc))

    selected = next(
        (
            slot for slot in slots
            if datetime.fromisoformat(
                slot["starts_at"]
            ).astimezone(timezone.utc) == requested_start
        ),
        None,
    )

    if not selected:
        raise HTTPException(
            409,
            "This appointment slot is no longer available"
        )

    starts_at = datetime.fromisoformat(selected["starts_at"])
    ends_at = datetime.fromisoformat(selected["ends_at"])

    booking = Booking(
        booking_code=f"BK-{token_hex(5).upper()}",
        branch_id=branch.id,
        customer_user_id=user.id,
        customer_name=data.customer_name,
        customer_phone=data.customer_phone,
        customer_email=data.customer_email,
        status="pending",
        payment_status="unpaid",
        total_amount=service.price_amount,
        currency=service.currency,
    )

    db.add(booking)

    try:
        db.flush()

        item = BookingItem(
            booking_id=booking.id,
            service_id=service.id,
            employee_id=employee.id,
            starts_at=starts_at,
            ends_at=ends_at,
            duration_minutes=service.duration_minutes,
            price_amount=service.price_amount,
            currency=service.currency,
            blocks_availability=True,
        )

        db.add(item)
        db.commit()
        db.refresh(booking)
        db.refresh(item)

        return booking_payload(booking, item)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409,
            "This time was just booked. Choose another slot."
        )

    except Exception:
        db.rollback()
        raise


@router.get("/bookings/my")
def my_bookings(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    expire_stale_bookings(db)

    rows = db.execute(
        select(Booking, BookingItem)
        .join(BookingItem, BookingItem.booking_id == Booking.id)
        .where(Booking.customer_user_id == user.id)
        .order_by(Booking.created_at.desc())
    ).all()

    return [
        booking_payload(booking, item)
        for booking, item in rows
    ]


@router.get("/business/bookings")
def business_bookings(
    booking_status: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    business = require_business(db, user)

    expire_stale_bookings(db)

    query = (
        select(Booking, BookingItem)
        .join(BookingItem, BookingItem.booking_id == Booking.id)
        .join(Branch, Branch.id == Booking.branch_id)
        .where(Branch.business_id == business.id)
        .order_by(Booking.created_at.desc())
    )

    if booking_status:
        valid_statuses = {
            "pending", "confirmed", "cancelled",
            "completed", "expired"
        }
        if booking_status not in valid_statuses:
            raise HTTPException(422, "Invalid booking status")

        query = query.where(Booking.status == booking_status)

    rows = db.execute(query).all()

    return [
        booking_payload(booking, item)
        for booking, item in rows
    ]


@router.patch("/business/bookings/{booking_id}/status")
def update_booking_status(
    booking_id: UUID,
    data: BookingStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    business = require_business(db, user)

    row = db.execute(
        select(Booking, BookingItem)
        .join(BookingItem, BookingItem.booking_id == Booking.id)
        .join(Branch, Branch.id == Booking.branch_id)
        .where(
            Booking.id == booking_id,
            Branch.business_id == business.id,
        )
    ).first()

    if not row:
        raise HTTPException(404, "Booking not found")

    booking, item = row

    allowed = {
        "pending": {"confirmed", "cancelled"},
        "confirmed": {"completed", "cancelled"},
        "cancelled": set(),
        "completed": set(),
        "expired": set(),
    }

    if data.status not in allowed.get(booking.status, set()):
        raise HTTPException(
            409,
            f"Cannot change booking from {booking.status} to {data.status}"
        )

    booking.status = data.status

    if data.status == "cancelled":
        item.blocks_availability = False

    db.commit()
    db.refresh(booking)
    db.refresh(item)

    return booking_payload(booking, item)


@router.post("/bookings/{booking_id}/cancel")
def cancel_my_booking(
    booking_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    row = db.execute(
        select(Booking, BookingItem)
        .join(BookingItem, BookingItem.booking_id == Booking.id)
        .where(
            Booking.id == booking_id,
            Booking.customer_user_id == user.id,
        )
    ).first()

    if not row:
        raise HTTPException(404, "Booking not found")

    booking, item = row

    if booking.status not in {"pending", "confirmed"}:
        raise HTTPException(
            409,
            "This booking cannot be cancelled"
        )

    booking.status = "cancelled"
    item.blocks_availability = False

    db.commit()
    db.refresh(booking)
    db.refresh(item)

    return booking_payload(booking, item)
