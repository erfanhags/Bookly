from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.businesses.models import Business
from app.modules.branches.models import Branch
from app.modules.services.models import Service
from app.modules.bookings.availability import (
    get_eligible_employees,
    service_is_offered_at_branch,
)
from app.modules.employees.models import Employee

router = APIRouter(prefix="/api/public", tags=["Public"])


def value(obj: Any, key: str, default=None):
    return getattr(obj, key, default)


def like_pattern(text: str) -> str:
    """Escape LIKE wildcards so a search for '%' or '_' matches literally."""
    escaped = (
        text.strip()
        .replace("\\", "\\\\")
        .replace("%", "\\%")
        .replace("_", "\\_")
    )
    return f"%{escaped}%"


def business_data(business: Business, branches: list, services: list):
    return {
        "id": str(business.id),
        "name": value(business, "name"),
        "slug": value(business, "slug"),
        "description": value(business, "description"),
        "category_id": (
            str(value(business, "category_id"))
            if value(business, "category_id") is not None
            else None
        ),
        "phone": value(business, "contact_phone"),
        "website": value(business, "website"),
        "branches": [
            {
                "id": str(branch.id),
                "name": branch.name,
                "address": value(branch, "address"),
                "city": value(branch, "city"),
                "phone": value(branch, "phone"),
                "latitude": value(branch, "latitude"),
                "longitude": value(branch, "longitude"),
            }
            for branch in branches
        ],
        "services": [
            {
                "id": str(service.id),
                "name": service.name,
                "description": value(service, "description"),
                "duration_minutes": value(service, "duration_minutes"),
                "price_amount": float(value(service, "price_amount", 0) or 0),
                "currency": value(service, "currency", "IRR"),
            }
            for service in services
        ],
    }


@router.get("/businesses")
def list_businesses(
    q: str | None = Query(default=None, max_length=100),
    city: str | None = Query(default=None, max_length=100),
    category_id: UUID | None = None,
    db: Session = Depends(get_db),
):
    statement = select(Business)

    if hasattr(Business, "status"):
        statement = statement.where(Business.status == "active")

    if q:
        search = like_pattern(q)
        conditions = [Business.name.ilike(search, escape="\\")]

        if hasattr(Business, "description"):
            conditions.append(Business.description.ilike(search, escape="\\"))

        statement = statement.where(or_(*conditions))

    if category_id and hasattr(Business, "category_id"):
        statement = statement.where(Business.category_id == category_id)

    businesses = db.scalars(statement.order_by(Business.name).limit(100)).all()

    results = []

    for business in businesses:
        branch_query = select(Branch).where(
            Branch.business_id == business.id
        )

        if hasattr(Branch, "is_active"):
            branch_query = branch_query.where(Branch.is_active.is_(True))

        if city:
            branch_query = branch_query.where(
                Branch.city.ilike(like_pattern(city), escape="\\")
            )

        branches = db.scalars(branch_query).all()

        if city and not branches:
            continue

        service_query = select(Service).where(
            Service.business_id == business.id
        )

        if hasattr(Service, "is_active"):
            service_query = service_query.where(Service.is_active.is_(True))

        services = db.scalars(service_query).all()

        results.append(business_data(business, branches, services))

    return {"items": results, "total": len(results)}


@router.get("/businesses/{business_id}")
def get_business(
    business_id: UUID,
    db: Session = Depends(get_db),
):
    business = db.scalar(
        select(Business).where(Business.id == business_id)
    )

    if not business:
        raise HTTPException(status_code=404, detail="Business not found")

    if hasattr(Business, "status") and business.status != "active":
        raise HTTPException(status_code=404, detail="Business not found")

    branches_query = select(Branch).where(
        Branch.business_id == business.id
    )

    if hasattr(Branch, "is_active"):
        branches_query = branches_query.where(Branch.is_active.is_(True))

    branches = db.scalars(branches_query).all()

    services_query = select(Service).where(
        Service.business_id == business.id
    )

    if hasattr(Service, "is_active"):
        services_query = services_query.where(Service.is_active.is_(True))

    services = db.scalars(services_query).all()

    return business_data(business, branches, services)


@router.get("/branches/{branch_id}/employees")
def list_branch_employees(
    branch_id: UUID,
    service_id: UUID | None = None,
    db: Session = Depends(get_db),
):
    branch = db.get(Branch, branch_id)

    if not branch or not branch.is_active:
        raise HTTPException(status_code=404, detail="Branch not found")

    business = db.get(Business, branch.business_id)

    if not business or business.status != "active":
        raise HTTPException(status_code=404, detail="Branch not found")

    if service_id:
        service = db.get(Service, service_id)

        if (
            not service
            or not service.is_active
            or service.business_id != branch.business_id
            or not service_is_offered_at_branch(db, branch, service)
        ):
            raise HTTPException(status_code=404, detail="Service not found")

        # Only employees who can really perform this service at this branch.
        employees = get_eligible_employees(db, branch, service)
    else:
        employees = db.scalars(
            select(Employee)
            .where(
                Employee.business_id == branch.business_id,
                Employee.is_active.is_(True),
            )
            .order_by(Employee.full_name)
        ).all()

    return {
        "items": [
            {
                "id": str(employee.id),
                "full_name": employee.full_name,
                "job_title": value(employee, "job_title"),
            }
            for employee in employees
        ],
        "total": len(employees),
    }
