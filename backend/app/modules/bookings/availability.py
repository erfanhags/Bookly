from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select, or_
from sqlalchemy.orm import Session

from app.modules.branches.models import Branch
from app.modules.services.models import Service
from app.modules.employees.models import Employee
from app.modules.schedules.models import (
    BranchWorkingHours,
    EmployeeWorkingHours,
    TimeOff,
)
from app.modules.bookings.models import Booking, BookingItem


def get_branch_timezone(branch: Branch) -> ZoneInfo:
    timezone_name = branch.timezone or "Asia/Tehran"

    try:
        return ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        raise ValueError("Invalid branch timezone")


def intervals_overlap(a_start, a_end, b_start, b_end):
    return a_start < b_end and a_end > b_start


def normalize_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc)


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

    branch = db.get(Branch, branch_id)

    if not branch or not branch.is_active:
        raise ValueError("Branch not found or inactive")

    service = db.get(Service, service_id)

    if not service or not service.is_active:
        raise ValueError("Service not found or inactive")

    if service.business_id != branch.business_id:
        raise ValueError("Service does not belong to this business")

    duration = int(service.duration_minutes)

    if duration <= 0:
        raise ValueError("Invalid service duration")

    tz = get_branch_timezone(branch)
    now = datetime.now(tz)

    if target_date < now.date():
        return []

    day_start = datetime.combine(
        target_date,
        time.min,
        tzinfo=tz,
    )

    day_end = day_start + timedelta(days=1)

    day_start_utc = day_start.astimezone(timezone.utc)
    day_end_utc = day_end.astimezone(timezone.utc)

    weekday = target_date.weekday()

    employee_query = select(Employee).where(
        Employee.business_id == branch.business_id,
        Employee.is_active.is_(True),
    )

    if employee_id:
        employee_query = employee_query.where(
            Employee.id == employee_id
        )

    employees = db.scalars(employee_query).all()

    slots = []

    for employee in employees:

        employee_hours = db.scalars(
            select(EmployeeWorkingHours).where(
                EmployeeWorkingHours.employee_id == employee.id,
                EmployeeWorkingHours.branch_id == branch_id,
                EmployeeWorkingHours.weekday == weekday,
            )
        ).first()

        if employee_hours:
            hours = employee_hours
        else:
            hours = db.scalars(
                select(BranchWorkingHours).where(
                    BranchWorkingHours.branch_id == branch_id,
                    BranchWorkingHours.weekday == weekday,
                )
            ).first()

        if not hours:
            continue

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

        blocked = []

        for item in bookings:
            blocked.append(
                (
                    normalize_utc(item.starts_at),
                    normalize_utc(item.ends_at),
                )
            )

        for item in time_offs:
            blocked.append(
                (
                    normalize_utc(item.starts_at),
                    normalize_utc(item.ends_at),
                )
            )

        candidate = work_start

        while candidate + timedelta(minutes=duration) <= work_end:

            candidate_end = candidate + timedelta(minutes=duration)

            if candidate >= now:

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

                if not conflict:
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
