from datetime import date as DateType, datetime

from pydantic import BaseModel, Field


class HolidayCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    date: DateType
    description: str | None = Field(default=None, max_length=500)
    isRecurring: bool = False
    isActive: bool = True


class HolidayUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    date: DateType | None = None
    description: str | None = Field(default=None, max_length=500)
    isRecurring: bool | None = None
    isActive: bool | None = None


class HolidayOut(BaseModel):
    id: str
    name: str
    date: DateType
    description: str | None = None
    isRecurring: bool
    isActive: bool
    createdAt: datetime
    updatedAt: datetime
