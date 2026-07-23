"""Shared compact day labels for Telegram keyboards."""

from datetime import date

from app.core.constants import SLOT_DAY_TODAY, SLOT_DAY_TOMORROW, WEEKDAY_SHORT_UA


def format_day_label(day: date, *, today: date) -> str:
    """Format a compact Ukrainian day label (today / tomorrow / weekday + date)."""
    if day == today:
        return SLOT_DAY_TODAY
    if day.toordinal() - today.toordinal() == 1:
        return SLOT_DAY_TOMORROW
    return f"{WEEKDAY_SHORT_UA[day.weekday()]} {day.strftime('%d.%m')}"
