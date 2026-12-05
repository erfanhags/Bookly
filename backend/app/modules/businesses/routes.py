
import uuid
from collections import defaultdict
from datetime import time, datetime
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.security import decode_access_token
from app.modules.users.models import User
from app.modules.businesses.models import Business
from app.modules.memberships.models import BusinessMembership
from app.modules.branches.models import Branch
from app.modules.services.models import Service
from app.modules.employees.branches import EmployeeBranch
from app.modules.employees.models import Employee
from app.modules.services.assignments import BranchService, EmployeeService
from app.modules.schedules.models import (
    BranchWorkingHours,
    EmployeeWorkingHours,
    TimeOff,
)


router = APIRouter(prefix="/business", tags=["Business"])
security = HTTPBearer()


# =========================================================
# AUTHENTICATION
# =========================================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db),
):
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(payload["sub"])
    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
        )

    user = db.get(User, user_id)

    if not user or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="User not found or inactive",
        )

    if user.role != "business_owner":
        raise HTTPException(
            status_code=403,
            detail="Business owner access required",
        )

    return user


def get_business(db: Session, user: User):
    membership = (
        db.query(BusinessMembership)
        .filter(BusinessMembership.user_id == user.id)
        .first()
    )

    if not membership:
        raise HTTPException(
            status_code=404,
            detail="Business not found",
        )

    business = db.get(Business, membership.business_id)

    if not business:
        raise HTTPException(
            status_code=404,
            detail="Business not found",
        )

    return business


def verify_business_resource(db, model, resource_id, business_id):
    resource = db.get(model, resource_id)

    if not resource or resource.business_id != business_id:
        raise HTTPException(
            status_code=404,
            detail="Resource not found",
        )

    return resource


# =========================================================
# SCHEMAS
# =========================================================

def validate_timezone_name(value: str | None) -> str | None:
    if value is None:
        return value

    try:
        ZoneInfo(value)
    except Exception:
        raise ValueError(
            "Unknown timezone. Use an IANA name such as Asia/Tehran"
        )

    return value


def clean_updates(data: BaseModel, non_nullable: set[str]) -> dict:
    """
    PATCH helper: only fields the client actually sent, and an explicit
    `null` is rejected for columns that are NOT NULL (it would otherwise
    fail inside the database and surface as a 500).
    """
    updates = data.model_dump(exclude_unset=True)

    for key in non_nullable:
        if key in updates and updates[key] is None:
            raise HTTPException(
                status_code=422,
                detail=f"{key} cannot be null",
            )

    return updates


class BusinessUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = None
    contact_email: str | None = Field(default=None, max_length=255)
    contact_phone: str | None = Field(default=None, max_length=20)
    website: str | None = Field(default=None, max_length=255)


class BranchCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    slug: str | None = Field(default=None, min_length=2, max_length=180)
    address: str = Field(min_length=1)
    city: str = Field(min_length=1, max_length=100)
    country_code: str = Field(default="IR", min_length=2, max_length=2)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    timezone: str = Field(default="Asia/Tehran", max_length=64)
    phone: str | None = Field(default=None, max_length=20)

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value):
        return validate_timezone_name(value)


class BranchUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    slug: str | None = Field(default=None, min_length=2, max_length=180)
    address: str | None = Field(default=None, min_length=1)
    city: str | None = Field(default=None, min_length=1, max_length=100)
    country_code: str | None = Field(default=None, min_length=2, max_length=2)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    timezone: str | None = Field(default=None, max_length=64)
    phone: str | None = Field(default=None, max_length=20)
    is_active: bool | None = None

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value):
        return validate_timezone_name(value)


class ServiceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str | None = None
    duration_minutes: int = Field(gt=0, le=1440)
    price_amount: int = Field(ge=0, le=2_000_000_000)
    currency: str = Field(default="IRR", min_length=3, max_length=3)


class ServiceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = None
    duration_minutes: int | None = Field(default=None, gt=0, le=1440)
    price_amount: int | None = Field(default=None, ge=0, le=2_000_000_000)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    is_active: bool | None = None


class EmployeeCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=20)
    job_title: str | None = Field(default=None, max_length=100)


class EmployeeUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=20)
    job_title: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None


class BranchHoursCreate(BaseModel):
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time


class EmployeeHoursCreate(BaseModel):
    branch_id: uuid.UUID
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time


class WorkingHoursItem(BaseModel):
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time


class BranchHoursReplace(BaseModel):
    hours: list[WorkingHoursItem] = Field(max_length=70)


class EmployeeHoursReplace(BaseModel):
    branch_id: uuid.UUID
    hours: list[WorkingHoursItem] = Field(max_length=70)


class TimeOffCreate(BaseModel):
    employee_id: uuid.UUID
    branch_id: uuid.UUID | None = None
    starts_at: datetime
    ends_at: datetime
    reason: str | None = Field(default=None, max_length=255)


class EmployeeIdsPayload(BaseModel):
    employee_ids: list[uuid.UUID] = Field(max_length=500)


class BranchIdsPayload(BaseModel):
    branch_ids: list[uuid.UUID] = Field(max_length=200)


class ServiceIdsPayload(BaseModel):
    service_ids: list[uuid.UUID] = Field(max_length=500)


def validate_hours_items(items: list[WorkingHoursItem]) -> None:
    """Each interval must be valid, and intervals of one day must not overlap."""
    by_day = defaultdict(list)

    for item in items:
        if item.end_time <= item.start_time:
            raise HTTPException(
                status_code=422,
                detail="End time must be after start time",
            )
        by_day[item.weekday].append(item)

    for day_items in by_day.values():
        day_items.sort(key=lambda i: i.start_time)

        for first, second in zip(day_items, day_items[1:]):
            if second.start_time < first.end_time:
                raise HTTPException(
                    status_code=422,
                    detail="Working hours of the same day must not overlap",
                )


def ensure_no_overlap(db, model, scope, weekday, start_time, end_time):
    clash = db.scalar(
        select(model.id)
        .where(
            *scope,
            model.weekday == weekday,
            model.start_time < end_time,
            model.end_time > start_time,
        )
        .limit(1)
    )

    if clash:
        raise HTTPException(
            status_code=409,
            detail=(
                "These hours overlap existing hours for the same day. "
                "Delete them first, or use PUT to replace all hours at once."
            ),
        )


def verify_all_owned(db, model, ids, business_id) -> set:
    """All ids must exist and belong to this business."""
    unique_ids = set(ids)

    if not unique_ids:
        return unique_ids

    owned = db.scalar(
        select(func.count(model.id)).where(
            model.id.in_(unique_ids),
            model.business_id == business_id,
        )
    )

    if owned != len(unique_ids):
        raise HTTPException(
            status_code=404,
            detail="Resource not found",
        )

    return unique_ids


# =========================================================
# BUSINESS PROFILE
# =========================================================

@router.get("/me")
def business_profile(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    return {
        "id": str(business.id),
        "name": business.name,
        "slug": business.slug,
        "description": business.description,
        "category_id": str(business.category_id) if business.category_id else None,
        "contact_email": business.contact_email,
        "contact_phone": business.contact_phone,
        "website": business.website,
        "status": business.status,
        "created_at": business.created_at,
    }


@router.patch("/me")
def update_business_profile(
    data: BusinessUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    updates = clean_updates(data, {"name"})

    for key, value in updates.items():
        setattr(business, key, value)

    db.commit()
    db.refresh(business)

    return {
        "message": "Business profile updated",
        "name": business.name,
    }


# =========================================================
# BRANCHES
# =========================================================

@router.get("/branches")
def list_branches(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    branches = (
        db.query(Branch)
        .filter(Branch.business_id == business.id)
        .order_by(Branch.name)
        .all()
    )

    return [
        {
            "id": str(item.id),
            "name": item.name,
            "slug": item.slug,
            "address": item.address,
            "city": item.city,
            "country_code": item.country_code,
            "latitude": float(item.latitude) if item.latitude is not None else None,
            "longitude": float(item.longitude) if item.longitude is not None else None,
            "timezone": item.timezone,
            "phone": item.phone,
            "is_active": item.is_active,
        }
        for item in branches
    ]


@router.post("/branches", status_code=201)
def create_branch(
    data: BranchCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    branch_data = data.model_dump()

    slug = branch_data.pop("slug", None)

    if not slug:
        slug = f"branch-{uuid.uuid4().hex[:12]}"

    branch = Branch(
        business_id=business.id,
        slug=slug,
        **branch_data,
    )

    db.add(branch)

    try:
        db.commit()
        db.refresh(branch)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Branch slug already exists",
        )

    return {
        "id": str(branch.id),
        "slug": branch.slug,
        "message": "Branch created successfully",
    }


@router.patch("/branches/{branch_id}")
def update_branch(
    branch_id: uuid.UUID,
    data: BranchUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    branch = verify_business_resource(
        db,
        Branch,
        branch_id,
        business.id,
    )

    updates = clean_updates(
        data,
        {"name", "address", "city", "country_code", "timezone", "is_active"},
    )

    if updates.get("slug") is None:
        updates.pop("slug", None)

    for key, value in updates.items():
        setattr(branch, key, value)

    try:
        db.commit()
        db.refresh(branch)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Branch slug already exists",
        )

    return {
        "message": "Branch updated successfully",
    }


@router.delete("/branches/{branch_id}")
def deactivate_branch(
    branch_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    branch = verify_business_resource(
        db,
        Branch,
        branch_id,
        business.id,
    )

    branch.is_active = False
    db.commit()

    return {
        "message": "Branch deactivated successfully",
    }


# =========================================================
# SERVICES
# =========================================================

@router.get("/services")
def list_services(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    services = (
        db.query(Service)
        .filter(Service.business_id == business.id)
        .order_by(Service.name)
        .all()
    )

    return [
        {
            "id": str(item.id),
            "name": item.name,
            "description": item.description,
            "duration_minutes": item.duration_minutes,
            "price_amount": item.price_amount,
            "currency": item.currency,
            "is_active": item.is_active,
        }
        for item in services
    ]


@router.post("/services", status_code=201)
def create_service(
    data: ServiceCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    service = Service(
        business_id=business.id,
        **data.model_dump(),
    )

    db.add(service)
    db.commit()
    db.refresh(service)

    return {
        "id": str(service.id),
        "message": "Service created successfully",
    }


@router.patch("/services/{service_id}")
def update_service(
    service_id: uuid.UUID,
    data: ServiceUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    service = verify_business_resource(
        db,
        Service,
        service_id,
        business.id,
    )

    updates = clean_updates(
        data,
        {"name", "duration_minutes", "price_amount", "currency", "is_active"},
    )

    for key, value in updates.items():
        setattr(service, key, value)

    db.commit()
    db.refresh(service)

    return {
        "message": "Service updated successfully",
    }


@router.delete("/services/{service_id}")
def deactivate_service(
    service_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    service = verify_business_resource(
        db,
        Service,
        service_id,
        business.id,
    )

    service.is_active = False
    db.commit()

    return {
        "message": "Service deactivated successfully",
    }


# =========================================================
# EMPLOYEES
# =========================================================

@router.get("/employees")
def list_employees(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    employees = (
        db.query(Employee)
        .filter(Employee.business_id == business.id)
        .order_by(Employee.full_name)
        .all()
    )

    return [
        {
            "id": str(item.id),
            "full_name": item.full_name,
            "phone": item.phone,
            "job_title": item.job_title,
            "is_active": item.is_active,
        }
        for item in employees
    ]


@router.post("/employees", status_code=201)
def create_employee(
    data: EmployeeCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    employee = Employee(
        business_id=business.id,
        **data.model_dump(),
    )

    db.add(employee)
    db.commit()
    db.refresh(employee)

    return {
        "id": str(employee.id),
        "message": "Employee created successfully",
    }


@router.patch("/employees/{employee_id}")
def update_employee(
    employee_id: uuid.UUID,
    data: EmployeeUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    employee = verify_business_resource(
        db,
        Employee,
        employee_id,
        business.id,
    )

    updates = clean_updates(data, {"full_name", "is_active"})

    for key, value in updates.items():
        setattr(employee, key, value)

    db.commit()
    db.refresh(employee)

    return {
        "message": "Employee updated successfully",
    }


@router.delete("/employees/{employee_id}")
def deactivate_employee(
    employee_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    employee = verify_business_resource(
        db,
        Employee,
        employee_id,
        business.id,
    )

    employee.is_active = False
    db.commit()

    return {
        "message": "Employee deactivated successfully",
    }


# =========================================================
# DASHBOARD SUMMARY
# =========================================================

@router.get("/dashboard/summary")
def dashboard_summary(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    branches_count = (
        db.query(func.count(Branch.id))
        .filter(
            Branch.business_id == business.id,
            Branch.is_active.is_(True),
        )
        .scalar()
        or 0
    )

    services_count = (
        db.query(func.count(Service.id))
        .filter(
            Service.business_id == business.id,
            Service.is_active.is_(True),
        )
        .scalar()
        or 0
    )

    employees_count = (
        db.query(func.count(Employee.id))
        .filter(
            Employee.business_id == business.id,
            Employee.is_active.is_(True),
        )
        .scalar()
        or 0
    )

    return {
        "business": {
            "id": str(business.id),
            "name": business.name,
            "status": business.status,
        },
        "statistics": {
            "active_branches": branches_count,
            "active_services": services_count,
            "active_employees": employees_count,
        },
    }


# =========================================================
# BRANCH WORKING HOURS
# =========================================================

@router.get("/branches/{branch_id}/working-hours")
def get_branch_hours(
    branch_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(
        db,
        Branch,
        branch_id,
        business.id,
    )

    hours = (
        db.query(BranchWorkingHours)
        .filter(BranchWorkingHours.branch_id == branch_id)
        .order_by(BranchWorkingHours.weekday)
        .all()
    )

    return [
        {
            "id": str(item.id),
            "weekday": item.weekday,
            "start_time": item.start_time,
            "end_time": item.end_time,
        }
        for item in hours
    ]


@router.post("/branches/{branch_id}/working-hours", status_code=201)
def create_branch_hours(
    branch_id: uuid.UUID,
    data: BranchHoursCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(
        db,
        Branch,
        branch_id,
        business.id,
    )

    if data.end_time <= data.start_time:
        raise HTTPException(
            status_code=422,
            detail="End time must be after start time",
        )

    ensure_no_overlap(
        db,
        BranchWorkingHours,
        [BranchWorkingHours.branch_id == branch_id],
        data.weekday,
        data.start_time,
        data.end_time,
    )

    hours = BranchWorkingHours(
        branch_id=branch_id,
        **data.model_dump(),
    )

    db.add(hours)

    try:
        db.commit()
        db.refresh(hours)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Working hours conflict or duplicate weekday",
        )

    return {
        "id": str(hours.id),
        "message": "Working hours created",
    }


@router.put("/branches/{branch_id}/working-hours")
def replace_branch_hours(
    branch_id: uuid.UUID,
    data: BranchHoursReplace,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Replace ALL working hours of the branch in one atomic step."""
    business = get_business(db, user)

    verify_business_resource(
        db,
        Branch,
        branch_id,
        business.id,
    )

    validate_hours_items(data.hours)

    db.execute(
        delete(BranchWorkingHours).where(
            BranchWorkingHours.branch_id == branch_id
        )
    )

    db.add_all(
        BranchWorkingHours(
            branch_id=branch_id,
            weekday=item.weekday,
            start_time=item.start_time,
            end_time=item.end_time,
        )
        for item in data.hours
    )

    db.commit()

    return {
        "message": "Working hours saved",
        "count": len(data.hours),
    }


@router.delete("/branches/{branch_id}/working-hours/{hours_id}")
def delete_branch_hours(
    branch_id: uuid.UUID,
    hours_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(
        db,
        Branch,
        branch_id,
        business.id,
    )

    hours = (
        db.query(BranchWorkingHours)
        .filter(
            BranchWorkingHours.id == hours_id,
            BranchWorkingHours.branch_id == branch_id,
        )
        .first()
    )

    if not hours:
        raise HTTPException(
            status_code=404,
            detail="Working hours not found",
        )

    db.delete(hours)
    db.commit()

    return {
        "message": "Working hours deleted",
    }


# =========================================================
# EMPLOYEE WORKING HOURS
# =========================================================

@router.get("/employees/{employee_id}/working-hours")
def get_employee_hours(
    employee_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(
        db,
        Employee,
        employee_id,
        business.id,
    )

    hours = (
        db.query(EmployeeWorkingHours)
        .filter(EmployeeWorkingHours.employee_id == employee_id)
        .order_by(
            EmployeeWorkingHours.branch_id,
            EmployeeWorkingHours.weekday,
        )
        .all()
    )

    return [
        {
            "id": str(item.id),
            "branch_id": str(item.branch_id),
            "weekday": item.weekday,
            "start_time": item.start_time,
            "end_time": item.end_time,
        }
        for item in hours
    ]


@router.post("/employees/{employee_id}/working-hours", status_code=201)
def create_employee_hours(
    employee_id: uuid.UUID,
    data: EmployeeHoursCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(
        db,
        Employee,
        employee_id,
        business.id,
    )

    verify_business_resource(
        db,
        Branch,
        data.branch_id,
        business.id,
    )

    if data.end_time <= data.start_time:
        raise HTTPException(
            status_code=422,
            detail="End time must be after start time",
        )

    ensure_no_overlap(
        db,
        EmployeeWorkingHours,
        [
            EmployeeWorkingHours.employee_id == employee_id,
            EmployeeWorkingHours.branch_id == data.branch_id,
        ],
        data.weekday,
        data.start_time,
        data.end_time,
    )

    hours = EmployeeWorkingHours(
        employee_id=employee_id,
        **data.model_dump(),
    )

    db.add(hours)

    try:
        db.commit()
        db.refresh(hours)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Employee working hours conflict or duplicate",
        )

    return {
        "id": str(hours.id),
        "message": "Employee working hours created",
    }


@router.put("/employees/{employee_id}/working-hours")
def replace_employee_hours(
    employee_id: uuid.UUID,
    data: EmployeeHoursReplace,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Replace ALL of an employee's working hours at one branch."""
    business = get_business(db, user)

    verify_business_resource(
        db,
        Employee,
        employee_id,
        business.id,
    )

    verify_business_resource(
        db,
        Branch,
        data.branch_id,
        business.id,
    )

    validate_hours_items(data.hours)

    db.execute(
        delete(EmployeeWorkingHours).where(
            EmployeeWorkingHours.employee_id == employee_id,
            EmployeeWorkingHours.branch_id == data.branch_id,
        )
    )

    db.add_all(
        EmployeeWorkingHours(
            employee_id=employee_id,
            branch_id=data.branch_id,
            weekday=item.weekday,
            start_time=item.start_time,
            end_time=item.end_time,
        )
        for item in data.hours
    )

    db.commit()

    return {
        "message": "Employee working hours saved",
        "count": len(data.hours),
    }


@router.delete("/employees/{employee_id}/working-hours/{hours_id}")
def delete_employee_hours(
    employee_id: uuid.UUID,
    hours_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(
        db,
        Employee,
        employee_id,
        business.id,
    )

    hours = (
        db.query(EmployeeWorkingHours)
        .filter(
            EmployeeWorkingHours.id == hours_id,
            EmployeeWorkingHours.employee_id == employee_id,
        )
        .first()
    )

    if not hours:
        raise HTTPException(
            status_code=404,
            detail="Employee working hours not found",
        )

    db.delete(hours)
    db.commit()

    return {
        "message": "Employee working hours deleted",
    }


# =========================================================
# EMPLOYEE TIME OFF
# =========================================================

@router.get("/time-off")
def list_time_off(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    records = (
        db.query(TimeOff)
        .join(Employee, Employee.id == TimeOff.employee_id)
        .filter(Employee.business_id == business.id)
        .order_by(TimeOff.starts_at)
        .all()
    )

    return [
        {
            "id": str(item.id),
            "employee_id": str(item.employee_id),
            "branch_id": str(item.branch_id) if item.branch_id else None,
            "starts_at": item.starts_at,
            "ends_at": item.ends_at,
            "reason": item.reason,
        }
        for item in records
    ]


@router.post("/time-off", status_code=201)
def create_time_off(
    data: TimeOffCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(
        db,
        Employee,
        data.employee_id,
        business.id,
    )

    if data.branch_id:
        verify_business_resource(
            db,
            Branch,
            data.branch_id,
            business.id,
        )

    if data.ends_at <= data.starts_at:
        raise HTTPException(
            status_code=422,
            detail="End date must be after start date",
        )

    record = TimeOff(**data.model_dump())

    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "id": str(record.id),
        "message": "Time off created successfully",
    }


@router.delete("/time-off/{time_off_id}")
def delete_time_off(
    time_off_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    record = (
        db.query(TimeOff)
        .join(Employee, Employee.id == TimeOff.employee_id)
        .filter(
            TimeOff.id == time_off_id,
            Employee.business_id == business.id,
        )
        .first()
    )

    if not record:
        raise HTTPException(
            status_code=404,
            detail="Time off not found",
        )

    db.delete(record)
    db.commit()

    return {
        "message": "Time off deleted successfully",
    }


# =========================================================
# ASSIGNMENTS (who performs which service, and where)
#
# An EMPTY list means "no restriction":
#   * service with no employees  -> any active employee can perform it
#   * employee with no branches  -> works at every branch
#   * branch with no services    -> offers every service
# =========================================================

@router.get("/services/{service_id}/employees")
def get_service_employees(
    service_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(db, Service, service_id, business.id)

    ids = db.scalars(
        select(EmployeeService.employee_id).where(
            EmployeeService.service_id == service_id
        )
    ).all()

    return {"employee_ids": [str(i) for i in ids]}


@router.put("/services/{service_id}/employees")
def set_service_employees(
    service_id: uuid.UUID,
    data: EmployeeIdsPayload,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(db, Service, service_id, business.id)

    employee_ids = verify_all_owned(db, Employee, data.employee_ids, business.id)

    db.execute(
        delete(EmployeeService).where(EmployeeService.service_id == service_id)
    )
    db.add_all(
        EmployeeService(employee_id=i, service_id=service_id)
        for i in employee_ids
    )
    db.commit()

    return {"message": "Service employees saved", "count": len(employee_ids)}


@router.get("/employees/{employee_id}/branches")
def get_employee_branches(
    employee_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(db, Employee, employee_id, business.id)

    ids = db.scalars(
        select(EmployeeBranch.branch_id).where(
            EmployeeBranch.employee_id == employee_id
        )
    ).all()

    return {"branch_ids": [str(i) for i in ids]}


@router.put("/employees/{employee_id}/branches")
def set_employee_branches(
    employee_id: uuid.UUID,
    data: BranchIdsPayload,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(db, Employee, employee_id, business.id)

    branch_ids = verify_all_owned(db, Branch, data.branch_ids, business.id)

    db.execute(
        delete(EmployeeBranch).where(EmployeeBranch.employee_id == employee_id)
    )
    db.add_all(
        EmployeeBranch(employee_id=employee_id, branch_id=i)
        for i in branch_ids
    )
    db.commit()

    return {"message": "Employee branches saved", "count": len(branch_ids)}


@router.get("/branches/{branch_id}/services")
def get_branch_services(
    branch_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(db, Branch, branch_id, business.id)

    ids = db.scalars(
        select(BranchService.service_id).where(
            BranchService.branch_id == branch_id
        )
    ).all()

    return {"service_ids": [str(i) for i in ids]}


@router.put("/branches/{branch_id}/services")
def set_branch_services(
    branch_id: uuid.UUID,
    data: ServiceIdsPayload,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    business = get_business(db, user)

    verify_business_resource(db, Branch, branch_id, business.id)

    service_ids = verify_all_owned(db, Service, data.service_ids, business.id)

    db.execute(
        delete(BranchService).where(BranchService.branch_id == branch_id)
    )
    db.add_all(
        BranchService(branch_id=branch_id, service_id=i)
        for i in service_ids
    )
    db.commit()

    return {"message": "Branch services saved", "count": len(service_ids)}
