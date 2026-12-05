from datetime import time

import pytest

from app.modules.bookings.availability import (
    get_available_slots,
    to_app_weekday,
)
from app.modules.employees.branches import EmployeeBranch
from app.modules.services.assignments import EmployeeService
from tests.factories import (
    add_hours,
    local_hhmm,
    make_booking,
    make_branch,
    make_business,
    make_employee,
    make_service,
    next_date_with_app_weekday,
    utc_at,
)
from datetime import date

SATURDAY, MONDAY = 0, 2


def setup_basic(db, minutes=60):
    business = make_business(db)
    branch = make_branch(db, business)
    service = make_service(db, business, minutes=minutes)
    employee = make_employee(db, business)
    return business, branch, service, employee


def slots_for(db, branch, service, day, **kwargs):
    return get_available_slots(
        db=db,
        branch_id=branch.id,
        service_id=service.id,
        target_date=day,
        step_minutes=60,
        **kwargs,
    )


def test_weekday_mapping_is_saturday_first():
    assert to_app_weekday(date(2026, 12, 5)) == 0   # Saturday
    assert to_app_weekday(date(2026, 12, 6)) == 1   # Sunday
    assert to_app_weekday(date(2026, 12, 7)) == 2   # Monday
    assert to_app_weekday(date(2026, 12, 10)) == 5  # Thursday
    assert to_app_weekday(date(2026, 12, 11)) == 6  # Friday


def test_saturday_hours_apply_to_saturday_not_monday(db):
    _, branch, service, _ = setup_basic(db)
    add_hours(db, branch, SATURDAY, time(9), time(11))

    saturday = next_date_with_app_weekday(SATURDAY)
    monday = next_date_with_app_weekday(MONDAY)

    assert [local_hhmm(s) for s in slots_for(db, branch, service, saturday)] == [
        "09:00",
        "10:00",
    ]
    assert slots_for(db, branch, service, monday) == []


def test_split_shift_with_lunch_break(db):
    _, branch, service, _ = setup_basic(db)
    add_hours(db, branch, SATURDAY, time(9), time(10))
    add_hours(db, branch, SATURDAY, time(14), time(15))

    saturday = next_date_with_app_weekday(SATURDAY)

    assert [local_hhmm(s) for s in slots_for(db, branch, service, saturday)] == [
        "09:00",
        "14:00",
    ]


def test_inactive_business_has_no_availability(db):
    business, branch, service, _ = setup_basic(db)
    add_hours(db, branch, SATURDAY, time(9), time(11))
    business.status = "pending"
    db.flush()

    with pytest.raises(ValueError, match="not available"):
        slots_for(db, branch, service, next_date_with_app_weekday(SATURDAY))


def test_service_with_employee_list_only_uses_those_employees(db):
    business, branch, service, employee_a = setup_basic(db)
    employee_b = make_employee(db, business, name="Employee B")
    add_hours(db, branch, SATURDAY, time(9), time(10))
    db.add(EmployeeService(employee_id=employee_a.id, service_id=service.id))
    db.flush()

    slots = slots_for(db, branch, service, next_date_with_app_weekday(SATURDAY))

    assert {s["employee_id"] for s in slots} == {str(employee_a.id)}
    assert str(employee_b.id) not in {s["employee_id"] for s in slots}


def test_employee_assigned_to_other_branch_is_excluded(db):
    business, branch, service, employee = setup_basic(db)
    other_branch = make_branch(db, business)
    add_hours(db, branch, SATURDAY, time(9), time(10))
    db.add(EmployeeBranch(employee_id=employee.id, branch_id=other_branch.id))
    db.flush()

    assert slots_for(db, branch, service, next_date_with_app_weekday(SATURDAY)) == []


def test_no_assignments_means_everyone_everywhere(db):
    _, branch, service, _ = setup_basic(db)
    add_hours(db, branch, SATURDAY, time(9), time(10))

    assert len(slots_for(db, branch, service, next_date_with_app_weekday(SATURDAY))) == 1


def test_booked_slot_is_blocked_until_cancelled(db):
    _, branch, service, employee = setup_basic(db)
    add_hours(db, branch, SATURDAY, time(9), time(11))
    saturday = next_date_with_app_weekday(SATURDAY)

    booking, item = make_booking(
        db, branch, service, employee, utc_at(saturday, 9)
    )

    assert [local_hhmm(s) for s in slots_for(db, branch, service, saturday)] == [
        "10:00"
    ]

    booking.status = "cancelled"
    item.blocks_availability = False
    db.flush()

    assert [local_hhmm(s) for s in slots_for(db, branch, service, saturday)] == [
        "09:00",
        "10:00",
    ]


def test_dates_beyond_booking_horizon_return_nothing(db):
    _, branch, service, _ = setup_basic(db)
    for day in range(7):
        add_hours(db, branch, day, time(9), time(11))

    from datetime import datetime, timedelta
    from tests.factories import TEHRAN

    far = datetime.now(TEHRAN).date() + timedelta(days=400)

    assert slots_for(db, branch, service, far) == []
