from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, func, distinct
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.security import decode_access_token
from app.modules.users.models import User
from app.modules.memberships.models import BusinessMembership
from app.modules.branches.models import Branch
from app.modules.bookings.models import Booking, BookingItem
from app.modules.services.models import Service


router = APIRouter(
    prefix="/business/dashboard",
    tags=["Business Analytics"],
)

bearer = HTTPBearer()


def get_authenticated_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    db: Session = Depends(get_db),
):
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = UUID(str(payload.get("sub")))
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token",
        )

    user = db.get(User, user_id)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="User is not active",
        )

    return user


def get_business_id(db: Session, user: User) -> UUID:
    membership = db.scalar(
        select(BusinessMembership).where(
            BusinessMembership.user_id == user.id
        )
    )

    if not membership:
        raise HTTPException(
            status_code=403,
            detail="Business access required",
        )

    return membership.business_id


def get_date_range(
    from_date: date | None,
    to_date: date | None,
):
    today = datetime.now(timezone.utc).date()

    end_date = to_date or today
    start_date = from_date or (end_date - timedelta(days=29))

    if start_date > end_date:
        raise HTTPException(
            status_code=422,
            detail="from_date cannot be after to_date",
        )

    if (end_date - start_date).days > 366:
        raise HTTPException(
            status_code=422,
            detail="Date range cannot exceed 366 days",
        )

    start_at = datetime.combine(
        start_date,
        time.min,
        tzinfo=timezone.utc,
    )
    end_at = datetime.combine(
        end_date + timedelta(days=1),
        time.min,
        tzinfo=timezone.utc,
    )

    return start_date, end_date, start_at, end_at


def business_booking_query(business_id: UUID):
    return (
        select(Booking.id)
        .join(Branch, Branch.id == Booking.branch_id)
        .where(Branch.business_id == business_id)
    )


@router.get("/analytics")
def get_business_analytics(
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_authenticated_user),
):
    business_id = get_business_id(db, user)

    start_date, end_date, start_at, end_at = get_date_range(
        from_date,
        to_date,
    )

    booking_ids = business_booking_query(business_id).subquery()

    period_items = (
        select(BookingItem)
        .join(Booking, Booking.id == BookingItem.booking_id)
        .where(
            Booking.id.in_(select(booking_ids.c.id)),
            BookingItem.starts_at >= start_at,
            BookingItem.starts_at < end_at,
        )
    )

    status_rows = db.execute(
        select(
            Booking.status,
            func.count(distinct(Booking.id)),
        )
        .join(BookingItem, BookingItem.booking_id == Booking.id)
        .where(
            Booking.id.in_(select(booking_ids.c.id)),
            BookingItem.starts_at >= start_at,
            BookingItem.starts_at < end_at,
        )
        .group_by(Booking.status)
    ).all()

    status_counts = {
        "pending": 0,
        "confirmed": 0,
        "cancelled": 0,
        "completed": 0,
        "expired": 0,
    }

    for status, count in status_rows:
        status_counts[status] = count

    total_bookings = sum(status_counts.values())

    paid_revenue = db.scalar(
        select(
            func.coalesce(func.sum(BookingItem.price_amount), 0)
        )
        .join(Booking, Booking.id == BookingItem.booking_id)
        .where(
            Booking.id.in_(select(booking_ids.c.id)),
            Booking.payment_status == "paid",
            BookingItem.starts_at >= start_at,
            BookingItem.starts_at < end_at,
        )
    )

    paid_bookings = db.scalar(
        select(func.count(distinct(Booking.id)))
        .join(BookingItem, BookingItem.booking_id == Booking.id)
        .where(
            Booking.id.in_(select(booking_ids.c.id)),
            Booking.payment_status == "paid",
            BookingItem.starts_at >= start_at,
            BookingItem.starts_at < end_at,
        )
    )

    now = datetime.now(timezone.utc)
    today_start = datetime.combine(
        now.date(),
        time.min,
        tzinfo=timezone.utc,
    )
    tomorrow_start = today_start + timedelta(days=1)

    today_bookings = db.scalar(
        select(func.count(distinct(Booking.id)))
        .join(BookingItem, BookingItem.booking_id == Booking.id)
        .where(
            Booking.id.in_(select(booking_ids.c.id)),
            BookingItem.starts_at >= today_start,
            BookingItem.starts_at < tomorrow_start,
            Booking.status.in_(["pending", "confirmed"]),
        )
    )

    upcoming_bookings = db.scalar(
        select(func.count(distinct(Booking.id)))
        .join(BookingItem, BookingItem.booking_id == Booking.id)
        .where(
            Booking.id.in_(select(booking_ids.c.id)),
            BookingItem.starts_at >= now,
            Booking.status.in_(["pending", "confirmed"]),
        )
    )

    daily_revenue_rows = db.execute(
        select(
            func.date(BookingItem.starts_at).label("booking_day"),
            func.coalesce(func.sum(BookingItem.price_amount), 0),
        )
        .join(Booking, Booking.id == BookingItem.booking_id)
        .where(
            Booking.id.in_(select(booking_ids.c.id)),
            Booking.payment_status == "paid",
            BookingItem.starts_at >= start_at,
            BookingItem.starts_at < end_at,
        )
        .group_by(func.date(BookingItem.starts_at))
        .order_by(func.date(BookingItem.starts_at))
    ).all()

    daily_revenue = [
        {
            "date": str(day),
            "amount": int(amount),
        }
        for day, amount in daily_revenue_rows
    ]

    popular_service_rows = db.execute(
        select(
            Service.id,
            Service.name,
            func.count(BookingItem.id),
            func.coalesce(func.sum(BookingItem.price_amount), 0),
        )
        .join(Service, Service.id == BookingItem.service_id)
        .join(Booking, Booking.id == BookingItem.booking_id)
        .where(
            Booking.id.in_(select(booking_ids.c.id)),
            BookingItem.starts_at >= start_at,
            BookingItem.starts_at < end_at,
            Booking.status != "cancelled",
        )
        .group_by(Service.id, Service.name)
        .order_by(func.count(BookingItem.id).desc())
        .limit(10)
    ).all()

    popular_services = [
        {
            "service_id": str(service_id),
            "service_name": name,
            "booking_count": int(count),
            "booking_value": int(amount),
        }
        for service_id, name, count, amount in popular_service_rows
    ]

    return {
        "period": {
            "from": start_date.isoformat(),
            "to": end_date.isoformat(),
            "timezone": "UTC",
        },
        "overview": {
            "total_bookings": int(total_bookings),
            "today_bookings": int(today_bookings or 0),
            "upcoming_bookings": int(upcoming_bookings or 0),
            "paid_bookings": int(paid_bookings or 0),
            "paid_revenue": int(paid_revenue or 0),
            "currency": "IRR",
        },
        "booking_statuses": status_counts,
        "daily_revenue": daily_revenue,
        "popular_services": popular_services,
    }


@router.get("/upcoming")
def get_upcoming_bookings(
    limit: int = Query(default=10, ge=1, le=100),
    db: Session = Depends(get_db),
    user: User = Depends(get_authenticated_user),
):
    business_id = get_business_id(db, user)
    now = datetime.now(timezone.utc)

    rows = db.execute(
        select(Booking, BookingItem, Service, Branch)
        .join(Branch, Branch.id == Booking.branch_id)
        .join(BookingItem, BookingItem.booking_id == Booking.id)
        .join(Service, Service.id == BookingItem.service_id)
        .where(
            Branch.business_id == business_id,
            BookingItem.starts_at >= now,
            Booking.status.in_(["pending", "confirmed"]),
        )
        .order_by(BookingItem.starts_at.asc())
        .limit(limit)
    ).all()

    return [
        {
            "booking_id": str(booking.id),
            "booking_code": booking.booking_code,
            "status": booking.status,
            "customer_name": booking.customer_name,
            "customer_phone": booking.customer_phone,
            "branch_name": branch.name,
            "service_name": service.name,
            "starts_at": item.starts_at.isoformat(),
            "ends_at": item.ends_at.isoformat(),
            "amount": item.price_amount,
            "currency": item.currency,
        }
        for booking, item, service, branch in rows
    ]
