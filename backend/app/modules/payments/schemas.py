from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PaymentCreate(BaseModel):
    booking_id: UUID
    idempotency_key: str = Field(min_length=8, max_length=100)


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    booking_id: UUID
    amount: int
    currency: str
    status: str
    provider: str
    authority: str | None
    provider_reference: str | None
    failure_reason: str | None
    paid_at: datetime | None
    created_at: datetime


class PaymentStartResponse(PaymentResponse):
    payment_url: str


class PaymentListItem(BaseModel):
    id: UUID
    booking_id: UUID
    amount: int
    currency: str
    status: str
    provider: str
    created_at: datetime
