from datetime import datetime
from enum import Enum
from zoneinfo import ZoneInfo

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
    DayPeriod.MORNING: "Доброго ранку",
    DayPeriod.DAY: "Доброго дня",
    DayPeriod.EVENING: "Доброго вечора",
    DayPeriod.NIGHT: "Доброї ночі",
}

START_GREETING_BODY = "я майстер манікюру Валерія, дякую що обрали мене, пропоную заповнити невеличку анкету"


def resolve_day_period(hour: int) -> DayPeriod:
    """Map hour of day to a greeting period."""
    if MORNING_HOUR_START <= hour < DAY_HOUR_START:
        return DayPeriod.MORNING
    if DAY_HOUR_START <= hour < EVENING_HOUR_START:
        return DayPeriod.DAY
    if EVENING_HOUR_START <= hour < NIGHT_HOUR_START:
        return DayPeriod.EVENING
    return DayPeriod.NIGHT


def build_start_greeting(*, now: datetime | None = None) -> str:
    """Build Ukrainian start greeting for the current local time."""
    timezone = ZoneInfo(settings.scheduler.timezone)
    current = now or datetime.now(tz=timezone)
    current = current.replace(tzinfo=timezone) if current.tzinfo is None else current.astimezone(timezone)

    period = resolve_day_period(current.hour)
    return f"{DAY_PERIOD_GREETING[period]}, {START_GREETING_BODY}"
