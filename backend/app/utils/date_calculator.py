from datetime import date, timedelta
from decimal import Decimal
from typing import Iterable

from app.core.exceptions import BadRequestError
from app.models.enums import DayPortion


def calculate_leave_duration(
    start_date: date,
    end_date: date,
    day_portion: DayPortion,
    weekend_days: Iterable[int],
    holiday_dates: set[date],
) -> Decimal:
    """Calculate working leave duration in Decimal days, excluding weekends and holidays."""
    if start_date > end_date:
        raise BadRequestError("Start date cannot be after end date")

    if day_portion != DayPortion.FULL and start_date != end_date:
        raise BadRequestError("Half-day leave can only be applied for a single day")

    weekend_set = set(weekend_days)
    working_days = 0
    current = start_date
    while current <= end_date:
        if current.weekday() not in weekend_set and current not in holiday_dates:
            working_days += 1
        current += timedelta(days=1)

    if working_days == 0:
        return Decimal("0.00")

    if day_portion != DayPortion.FULL:
        return Decimal("0.50")

    return Decimal(working_days).quantize(Decimal("0.01"))
