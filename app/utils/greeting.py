from datetime import datetime
from enum import Enum
from zoneinfo import ZoneInfo

from app.core.constants import (
    GREETING_DAY,
    GREETING_EVENING,
    GREETING_MORNING,
    GREETING_NIGHT,
    NEW_USER_GREETING_BODY,
    RETURNING_USER_GREETING_BODY,
)
from app.core.settings import settings


MORNING_HOUR_START = 5
DAY_HOUR_START = 12
EVENING_HOUR_START = 17
NIGHT_HOUR_START = 23


class DayPeriod(str, Enum):
    """Time-of-day period used for greetings."""

    MORNING = "morning"
    DAY = "day"
    EVENING = "evening"
    NIGHT = "night"


DAY_PERIOD_GREETING: dict[DayPeriod, str] = {
    DayPeriod.MORNING: GREETING_MORNING,
    DayPeriod.DAY: GREETING_DAY,
    DayPeriod.EVENING: GREETING_EVENING,
    DayPeriod.NIGHT: GREETING_NIGHT,
}

# Backward-compatible alias used by older tests/imports.
START_GREETING_BODY = NEW_USER_GREETING_BODY


def resolve_day_period(hour: int) -> DayPeriod:
    """Map hour of day to a greeting period."""
    if MORNING_HOUR_START <= hour < DAY_HOUR_START:
        return DayPeriod.MORNING
    if DAY_HOUR_START <= hour < EVENING_HOUR_START:
        return DayPeriod.DAY
    if EVENING_HOUR_START <= hour < NIGHT_HOUR_START:
        return DayPeriod.EVENING
    return DayPeriod.NIGHT


def build_start_greeting(
    *,
    is_new_user: bool,
    name: str | None = None,
    now: datetime | None = None,
) -> str:
    """Build Ukrainian start greeting for time, user type and optional name."""
    timezone = ZoneInfo(settings.scheduler.timezone)
    current = now or datetime.now(tz=timezone)
    current = current.replace(tzinfo=timezone) if current.tzinfo is None else current.astimezone(timezone)

    period = resolve_day_period(current.hour)
    body = NEW_USER_GREETING_BODY if is_new_user else RETURNING_USER_GREETING_BODY
    time_greeting = DAY_PERIOD_GREETING[period]
    normalized_name = name.strip() if name else ""

    if normalized_name:
        return f"{time_greeting}, {normalized_name}! {body}"
    return f"{time_greeting}, {body}"
