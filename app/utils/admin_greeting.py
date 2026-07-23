from datetime import datetime
from zoneinfo import ZoneInfo

from app.core.constants import ADMIN_MENU_GREETING
from app.core.settings import settings
from app.utils.greeting import DAY_PERIOD_GREETING, resolve_day_period


def build_admin_menu_greeting(*, today_count: int, now: datetime | None = None) -> str:
    """Build admin /admin greeting with today's appointment count."""
    timezone = ZoneInfo(settings.scheduler.timezone)
    current = now or datetime.now(tz=timezone)
    current = current.replace(tzinfo=timezone) if current.tzinfo is None else current.astimezone(timezone)
    greeting = DAY_PERIOD_GREETING[resolve_day_period(current.hour)]
    return ADMIN_MENU_GREETING.format(greeting=greeting, count=today_count)
