from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.businesses.models import Business
from app.modules.branches.models import Branch
from app.modules.services.models import Service
from app.modules.employees.models import Employee

router = APIRouter(prefix="/api/public", tags=["Public"])


def value(obj: Any, key: str, default=None):
    return getattr(obj, key, default)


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
    city: str | None = None,
    category_id: str | None = None,
    db: Session = Depends(get_db),
):
    statement = select(Business)

    if hasattr(Business, "status"):
        statement = statement.where(Business.status == "active")

    if q:
        search = f"%{q.strip()}%"
        conditions = [Business.name.ilike(search)]

        if hasattr(Business, "description"):
            conditions.append(Business.description.ilike(search))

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
            branch_query = branch_query.where(Branch.city.ilike(f"%{city}%"))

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
    business_id: str,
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
    branch_id: str,
    db: Session = Depends(get_db),
):
    branch = db.get(Branch, branch_id)

    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found")

    employees_query = select(Employee).where(
        Employee.business_id == branch.business_id
    )

    if hasattr(Employee, "is_active"):
        employees_query = employees_query.where(Employee.is_active.is_(True))

    employees = db.scalars(employees_query).all()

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
