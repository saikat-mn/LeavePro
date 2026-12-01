from datetime import datetime

from pydantic import BaseModel, Field

from app.models.enums import NotificationType


class NotificationOut(BaseModel):
    id: str
    userId: str
    title: str
    message: str
    type: NotificationType
    relatedEntityType: str | None = None
    relatedEntityId: str | None = None
    isRead: bool
    readAt: datetime | None = None
    createdAt: datetime


class AnnouncementCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=150)
    message: str = Field(min_length=5, max_length=2000)
    departmentId: str | None = None
