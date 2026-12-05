import uuid
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from app.modules.bookings.models import Booking, BookingItem
from app.modules.branches.models import Branch
from app.modules.businesses.models import Business
from app.modules.employees.models import Employee
from app.modules.schedules.models import BranchWorkingHours
from app.modules.services.models import Service
from app.modules.users.models import User

TEHRAN = ZoneInfo("Asia/Tehran")


def make_business(db, status="active"):
    business = Business(
        name="Test Salon",
        slug=f"salon-{uuid.uuid4().hex[:8]}",
        status=status,
    )
    db.add(business)
    db.flush()
    return business


def make_branch(db, business, tz="Asia/Tehran"):
    branch = Branch(
        business_id=business.id,
        name="Main",
        slug=f"branch-{uuid.uuid4().hex[:8]}",
        address="Somewhere 1",
        city="Tehran",
        country_code="IR",
        timezone=tz,
        is_active=True,
    )
    db.add(branch)
    db.flush()
    return branch


def make_service(db, business, minutes=60, price=500_000):
    service = Service(
        business_id=business.id,
        name="Haircut",
        duration_minutes=minutes,
        price_amount=price,
        currency="IRR",
        is_active=True,
    )
    db.add(service)
    db.flush()
    return service


def make_employee(db, business, name="Employee A"):
    employee = Employee(
        business_id=business.id,
        full_name=name,
        is_active=True,
    )
    db.add(employee)
    db.flush()
    return employee


def add_hours(db, branch, weekday, start, end):
    db.add(
        BranchWorkingHours(
            branch_id=branch.id,
            weekday=weekday,
            start_time=start,
            end_time=end,
        )
    )
    db.flush()


def make_user(db, role="customer", email=None):
    user = User(
        full_name="Test User",
        email=email or f"{uuid.uuid4().hex[:8]}@example.com",
        password_hash="x",
        role=role,
        is_active=True,
    )
    db.add(user)
    db.flush()
    return user


def make_booking(
    db,
    branch,
    service,
    employee,
    starts_at_utc,
    status="pending",
    payment_status="unpaid",
    created_at=None,
    customer=None,
):
    booking = Booking(
        booking_code=f"BK-{uuid.uuid4().hex[:10].upper()}",
        branch_id=branch.id,
        customer_user_id=customer.id if customer else None,
        customer_name="Customer",
        customer_phone="09120000000",
        status=status,
        payment_status=payment_status,
        total_amount=service.price_amount,
        currency="IRR",
    )
    if created_at:
        booking.created_at = created_at
        booking.updated_at = created_at

    db.add(booking)
    db.flush()

    item = BookingItem(
        booking_id=booking.id,
        service_id=service.id,
        employee_id=employee.id,
        starts_at=starts_at_utc,
        ends_at=starts_at_utc + timedelta(minutes=service.duration_minutes),
        duration_minutes=service.duration_minutes,
        price_amount=service.price_amount,
        currency="IRR",
        blocks_availability=status in ("pending", "confirmed"),
    )
    db.add(item)
    db.flush()
    return booking, item


def next_date_with_app_weekday(app_weekday: int, min_days_ahead: int = 2) -> date:
    """Next date (>= min_days_ahead from today in Tehran) with the given
    app weekday (0 = Saturday ... 6 = Friday)."""
    day = datetime.now(TEHRAN).date() + timedelta(days=min_days_ahead)

    while (day.weekday() + 2) % 7 != app_weekday:
        day += timedelta(days=1)

    return day


def local_hhmm(slot, tz=TEHRAN) -> str:
    return datetime.fromisoformat(slot["starts_at"]).astimezone(tz).strftime("%H:%M")


def utc_at(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute), tzinfo=TEHRAN).astimezone(
        timezone.utc
    )
