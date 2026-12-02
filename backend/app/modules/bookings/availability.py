
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.modules.branches.models import Branch
from app.modules.services.models import Service
from app.modules.services.assignments import BranchService, EmployeeService
from app.modules.employees.models import Employee
from app.modules.employees.branches import EmployeeBranch
from app.modules.schedules.models import (
    BranchWorkingHours,
    EmployeeWorkingHours,
    TimeOff,
)
from app.modules.bookings.models import BookingItem


def get_available_slots(
    db: Session,
    branch_id: UUID,
    service_id: UUID,
    target_date: date,
    employee_id: UUID | None = None,
    step_minutes: int = 15,
) -> list[dict]:
    """
    Return available appointment slots for a service and branch.
    All returned timestamps are UTC ISO strings.
    """

    if step_minutes <= 0:
        raise ValueError("step_minutes must be greater than zero")

    branch = db.get(Branch, branch_id)
    if not branch or not branch.is_active:
        return []

    service = db.get(Service, service_id)
    if not service or not service.is_active:
        return []

    branch_service = db.scalar(
        select(BranchService.id).where(
            BranchService.branch_id == branch_id,
            BranchService.service_id == service_id,
        )
    )
    if branch_service is None:
        return []

    timezone_name = branch.timezone or "Asia/Tehran"
    local_timezone = ZoneInfo(timezone_name)

    weekday = target_date.weekday()
    duration = timedelta(minutes=service.duration_minutes)

    branch_hours = db.scalars(
        select(BranchWorkingHours).where(
            BranchWorkingHours.branch_id == branch_id,
            BranchWorkingHours.weekday == weekday,
        )
    ).all()

    if not branch_hours:
        return []

    employee_query = (
        select(Employee)
        .join(
            EmployeeBranch,
            EmployeeBranch.employee_id == Employee.id,
        )
        .join(
            EmployeeService,
            EmployeeService.employee_id == Employee.id,
        )
        .where(
            EmployeeBranch.branch_id == branch_id,
            EmployeeService.service_id == service_id,
            Employee.business_id == branch.business_id,
            Employee.is_active.is_(True),
        )
    )

    if employee_id is not None:
        employee_query = employee_query.where(
            Employee.id == employee_id
        )

    employees = db.scalars(employee_query.distinct()).all()

    available_slots = []

    for employee in employees:
        employee_hours = db.scalars(
            select(EmployeeWorkingHours).where(
                EmployeeWorkingHours.employee_id == employee.id,
                EmployeeWorkingHours.branch_id == branch_id,
                EmployeeWorkingHours.weekday == weekday,
            )
        ).all()

        # If no employee-specific schedule exists, use branch hours.
        working_periods = employee_hours or branch_hours

        local_day_start = datetime.combine(
            target_date,
            time.min,
            tzinfo=local_timezone,
        )
        local_day_end = local_day_start + timedelta(days=1)

        day_start_utc = local_day_start.astimezone(timezone.utc)
        day_end_utc = local_day_end.astimezone(timezone.utc)

        bookings = db.scalars(
            select(BookingItem).where(
                BookingItem.employee_id == employee.id,
                BookingItem.blocks_availability.is_(True),
                BookingItem.starts_at < day_end_utc,
                BookingItem.ends_at > day_start_utc,
            )
        ).all()

        time_offs = db.scalars(
            select(TimeOff).where(
                TimeOff.employee_id == employee.id,
                or_(
                    TimeOff.branch_id.is_(None),
                    TimeOff.branch_id == branch_id,
                ),
                TimeOff.starts_at < day_end_utc,
                TimeOff.ends_at > day_start_utc,
            )
        ).all()

        blocked_periods = [
            (item.starts_at, item.ends_at)
            for item in bookings
        ]

        blocked_periods.extend(
            (item.starts_at, item.ends_at)
            for item in time_offs
        )

        for period in working_periods:
            local_start = datetime.combine(
                target_date,
                period.start_time,
                tzinfo=local_timezone,
            )
            local_end = datetime.combine(
                target_date,
                period.end_time,
                tzinfo=local_timezone,
            )

            candidate = local_start

            while candidate + duration <= local_end:
                candidate_end = candidate + duration

                start_utc = candidate.astimezone(timezone.utc)
                end_utc = candidate_end.astimezone(timezone.utc)

                overlaps = any(
                    start_utc < blocked_end
                    and end_utc > blocked_start
                    for blocked_start, blocked_end in blocked_periods
                )

                if not overlaps:
                    available_slots.append({
                        "employee_id": str(employee.id),
                        "employee_name": employee.full_name,
                        "starts_at": start_utc.isoformat(),
                        "ends_at": end_utc.isoformat(),
                        "duration_minutes": service.duration_minutes,
                        "price_amount": service.price_amount,
                        "currency": service.currency,
                    })

                candidate += timedelta(minutes=step_minutes)

    available_slots.sort(key=lambda slot: slot["starts_at"])

    return available_slots
