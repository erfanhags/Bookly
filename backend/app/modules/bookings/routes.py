
import logging
from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.bookings.availability import get_available_slots


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/bookings",
    tags=["Bookings"],
)


class AvailabilitySlot(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employee_id: UUID
    employee_name: str
    starts_at: str
    ends_at: str
    duration_minutes: int
    price_amount: int
    currency: str


@router.get("/availability", response_model=list[AvailabilitySlot])
def available_slots(
    branch_id: UUID,
    service_id: UUID,
    target_date: date,
    employee_id: UUID | None = None,
    step_minutes: int = Query(default=15, ge=5, le=120),
    db: Session = Depends(get_db),
):
    try:
        return get_available_slots(
            db=db,
            branch_id=branch_id,
            service_id=service_id,
            target_date=target_date,
            employee_id=employee_id,
            step_minutes=step_minutes,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        logger.exception("Availability lookup failed")
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve available booking slots",
        )
