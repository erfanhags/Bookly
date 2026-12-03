
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.auth.routes import get_current_user
from app.modules.bookings.models import Booking
from app.modules.branches.models import Branch
from app.modules.reviews.models import Review
from app.modules.reviews.schemas import (
    ReviewCreate,
    ReviewResponse,
    BusinessRatingResponse,
)

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("", response_model=ReviewResponse, status_code=201)
def create_review(
    payload: ReviewCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    booking = (
        db.query(Booking)
        .filter(
            Booking.id == payload.booking_id,
            Booking.customer_user_id == current_user.id,
        )
        .first()
    )

    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")

    if booking.status != "completed":
        raise HTTPException(
            status_code=400,
            detail="Only completed bookings can be reviewed",
        )

    existing = (
        db.query(Review)
        .filter(Review.booking_id == booking.id)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="This booking has already been reviewed",
        )

    branch = db.get(Branch, booking.branch_id)

    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found")

    review = Review(
        booking_id=booking.id,
        business_id=branch.business_id,
        customer_user_id=current_user.id,
        rating=payload.rating,
        comment=payload.comment,
    )

    db.add(review)
    db.commit()
    db.refresh(review)

    return review


@router.get("/business/{business_id}", response_model=list[ReviewResponse])
def get_business_reviews(
    business_id: UUID,
    db: Session = Depends(get_db),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    return (
        db.query(Review)
        .filter(Review.business_id == business_id)
        .order_by(Review.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )


@router.get(
    "/business/{business_id}/rating",
    response_model=BusinessRatingResponse,
)
def get_business_rating(
    business_id: UUID,
    db: Session = Depends(get_db),
):
    result = (
        db.query(
            func.avg(Review.rating),
            func.count(Review.id),
        )
        .filter(Review.business_id == business_id)
        .first()
    )

    average = float(result[0]) if result and result[0] is not None else 0.0
    count = int(result[1]) if result else 0

    return {
        "business_id": business_id,
        "average_rating": round(average, 2),
        "total_reviews": count,
    }
