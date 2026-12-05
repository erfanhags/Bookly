from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select, or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.modules.bookings.expiry import expire_stale_bookings
from app.modules.bookings.models import Booking, BookingItem
from app.modules.branches.models import Branch
from app.modules.businesses.models import Business
from app.modules.employees.branches import EmployeeBranch
from app.modules.employees.models import Employee
from app.modules.schedules.models import (
    BranchWorkingHours,
    EmployeeWorkingHours,
    TimeOff,
)
from app.modules.services.assignments import BranchService, EmployeeService
from app.modules.services.models import Service


def get_branch_timezone(branch: Branch) -> ZoneInfo:
    timezone_name = branch.timezone or "Asia/Tehran"

    try:
        return ZoneInfo(timezone_name)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("Invalid branch timezone")


def to_app_weekday(value: date) -> int:
    """
    Convert a calendar date to the weekday index stored in the database
    and used by the frontend: 0 = Saturday ... 5 = Thursday, 6 = Friday.

    (Python's date.weekday() is 0 = Monday ... 6 = Sunday.)
    """
    return (value.weekday() + 2) % 7


def intervals_overlap(a_start, a_end, b_start, b_end):
    return a_start < b_end and a_end > b_start


def normalize_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


def service_is_offered_at_branch(
    db: Session,
    branch: Branch,
    service: Service,
) -> bool:
    """
    If the branch has an explicit service list, the service must be on it.
    With no list configured, every service of the business is offered.
    """
    offered = set(
        db.scalars(
            select(BranchService.service_id).where(
                BranchService.branch_id == branch.id
            )
        ).all()
    )

    return not offered or service.id in offered


def get_eligible_employees(
    db: Session,
    branch: Branch,
    service: Service,
    employee_id: UUID | None = None,
) -> list[Employee]:
    """
    Employees who can perform `service` at `branch`.

    * If the service has an explicit employee list, only those employees.
      Otherwise any active employee of the business.
    * If an employee has explicit branch assignments, they must include this
      branch. An employee with none works at every branch.
    """
    query = select(Employee).where(
        Employee.business_id == branch.business_id,
        Employee.is_active.is_(True),
    )

    if employee_id:
        query = query.where(Employee.id == employee_id)

    allowed_for_service = set(
        db.scalars(
            select(EmployeeService.employee_id).where(
                EmployeeService.service_id == service.id
            )
        ).all()
    )

    if allowed_for_service:
        query = query.where(Employee.id.in_(allowed_for_service))

    employees = list(db.scalars(query.order_by(Employee.full_name)).all())

    if not employees:
        return []

    assignments = defaultdict(set)

    rows = db.execute(
        select(EmployeeBranch.employee_id, EmployeeBranch.branch_id).where(
            EmployeeBranch.employee_id.in_([e.id for e in employees])
        )
    ).all()

    for emp_id, br_id in rows:
        assignments[emp_id].add(br_id)

    return [
        employee
        for employee in employees
        if not assignments.get(employee.id)
        or branch.id in assignments[employee.id]
    ]


def get_available_slots(
    db: Session,
    branch_id: UUID,
    service_id: UUID,
    target_date: date,
    employee_id: UUID | None = None,
    step_minutes: int = 15,
):
    if step_minutes < 1 or step_minutes > 120:
        raise ValueError("Invalid slot interval")

    # Free the slots of abandoned, unpaid bookings before computing.
    expire_stale_bookings(db)

    branch = db.get(Branch, branch_id)

    if not branch or not branch.is_active:
        raise ValueError("Branch not found or inactive")

    business = db.get(Business, branch.business_id)

    if not business or business.status != "active":
        raise ValueError("This business is not available for booking")

    service = db.get(Service, service_id)

    if not service or not service.is_active:
        raise ValueError("Service not found or inactive")

    if service.business_id != branch.business_id:
        raise ValueError("Service does not belong to this business")

    if not service_is_offered_at_branch(db, branch, service):
        raise ValueError("This service is not offered at this branch")

    duration = int(service.duration_minutes)

    if duration <= 0:
        raise ValueError("Invalid service duration")

    tz = get_branch_timezone(branch)
    now = datetime.now(tz)

    if target_date < now.date():
        return []

    if target_date > now.date() + timedelta(days=settings.booking_max_days_ahead):
        return []

    earliest_start = now + timedelta(minutes=settings.booking_min_lead_minutes)

    day_start = datetime.combine(
        target_date,
        time.min,
        tzinfo=tz,
    )

    day_end = day_start + timedelta(days=1)

    day_start_utc = day_start.astimezone(timezone.utc)
    day_end_utc = day_end.astimezone(timezone.utc)

    weekday = to_app_weekday(target_date)

    employees = get_eligible_employees(db, branch, service, employee_id)

    branch_intervals = list(
        db.scalars(
            select(BranchWorkingHours)
            .where(
                BranchWorkingHours.branch_id == branch_id,
                BranchWorkingHours.weekday == weekday,
            )
            .order_by(BranchWorkingHours.start_time)
        ).all()
    )

    slots = []

    for employee in employees:

        employee_intervals = list(
            db.scalars(
                select(EmployeeWorkingHours)
                .where(
                    EmployeeWorkingHours.employee_id == employee.id,
                    EmployeeWorkingHours.branch_id == branch_id,
                    EmployeeWorkingHours.weekday == weekday,
                )
                .order_by(EmployeeWorkingHours.start_time)
            ).all()
        )

        # Personal hours (one or more intervals) override the branch hours.
        intervals = employee_intervals or branch_intervals

        if not intervals:
            continue

        time_offs = db.scalars(
            select(TimeOff).where(
                TimeOff.employee_id == employee.id,
                or_(
                    TimeOff.branch_id == branch_id,
                    TimeOff.branch_id.is_(None),
                ),
                TimeOff.starts_at < day_end_utc,
                TimeOff.ends_at > day_start_utc,
            )
        ).all()

        bookings = db.scalars(
            select(BookingItem)
            .join(
                Booking,
                Booking.id == BookingItem.booking_id,
            )
            .where(
                BookingItem.employee_id == employee.id,
                BookingItem.blocks_availability.is_(True),
                BookingItem.starts_at < day_end_utc,
                BookingItem.ends_at > day_start_utc,
                Booking.status.in_(["pending", "confirmed"]),
            )
        ).all()

        blocked = [
            (normalize_utc(item.starts_at), normalize_utc(item.ends_at))
            for item in list(bookings) + list(time_offs)
        ]

        seen_starts = set()

        for hours in intervals:
            work_start = datetime.combine(
                target_date,
                hours.start_time,
                tzinfo=tz,
            )

            work_end = datetime.combine(
                target_date,
                hours.end_time,
                tzinfo=tz,
            )

            if work_end <= work_start:
                continue

            candidate = work_start

            while candidate + timedelta(minutes=duration) <= work_end:

                candidate_end = candidate + timedelta(minutes=duration)

                if candidate >= earliest_start:
                    start_utc = candidate.astimezone(timezone.utc)
                    end_utc = candidate_end.astimezone(timezone.utc)

                    conflict = any(
                        intervals_overlap(
                            start_utc,
                            end_utc,
                            blocked_start,
                            blocked_end,
                        )
                        for blocked_start, blocked_end in blocked
                    )

                    # seen_starts also guards against overlapping duplicate
                    # intervals that may already exist in older data.
                    if not conflict and start_utc not in seen_starts:
                        seen_starts.add(start_utc)

                        slots.append({
                            "employee_id": str(employee.id),
                            "employee_name": employee.full_name,
                            "starts_at": start_utc.isoformat(),
                            "ends_at": end_utc.isoformat(),
                            "duration_minutes": duration,
                            "price_amount": int(service.price_amount),
                            "currency": service.currency,
                        })

                candidate += timedelta(minutes=step_minutes)

    slots.sort(
        key=lambda item: (
            item["starts_at"],
            item["employee_name"],
        )
    )

    return slots
