from datetime import datetime, timedelta, timezone

from app.modules.bookings.expiry import expire_stale_bookings
from tests.factories import (
    make_booking,
    make_branch,
    make_business,
    make_employee,
    make_service,
    next_date_with_app_weekday,
    utc_at,
)


def setup(db):
    business = make_business(db)
    return (
        make_branch(db, business),
        make_service(db, business),
        make_employee(db, business),
    )


def minutes_ago(minutes):
    return datetime.now(timezone.utc) - timedelta(minutes=minutes)


def test_old_unpaid_booking_is_expired_and_frees_its_slot(db):
    branch, service, employee = setup(db)
    day = next_date_with_app_weekday(0)

    booking, item = make_booking(
        db, branch, service, employee, utc_at(day, 9),
        created_at=minutes_ago(45),
    )

    assert expire_stale_bookings(db) == 1

    db.refresh(booking)
    db.refresh(item)
    assert booking.status == "expired"
    assert item.blocks_availability is False


def test_recent_unpaid_booking_keeps_its_slot(db):
    branch, service, employee = setup(db)
    day = next_date_with_app_weekday(0)

    booking, item = make_booking(
        db, branch, service, employee, utc_at(day, 9),
        created_at=minutes_ago(5),
    )

    assert expire_stale_bookings(db) == 0
    db.refresh(booking)
    assert booking.status == "pending"


def test_paid_booking_is_never_expired(db):
    branch, service, employee = setup(db)
    day = next_date_with_app_weekday(0)

    booking, _ = make_booking(
        db, branch, service, employee, utc_at(day, 9),
        payment_status="paid",
        created_at=minutes_ago(600),
    )

    assert expire_stale_bookings(db) == 0
    db.refresh(booking)
    assert booking.status == "pending"


def test_payment_in_progress_is_not_expired_quickly(db):
    branch, service, employee = setup(db)
    day = next_date_with_app_weekday(0)

    booking, _ = make_booking(
        db, branch, service, employee, utc_at(day, 9),
        payment_status="pending",
        created_at=minutes_ago(60),
    )

    assert expire_stale_bookings(db) == 0
