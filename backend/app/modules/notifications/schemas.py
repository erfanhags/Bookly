from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    booking_id: UUID | None
    title: str
    message: str
    notification_type: str
    is_read: bool
    created_at: datetime


class NotificationReadResponse(BaseModel):
    success: bool
    unread_count: int
