from datetime import date, datetime

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.bot.keyboards.pagination import build_pagination_row
from app.core.constants import (
    SLOT_DATE_CALLBACK_PREFIX,
    SLOT_DATE_PAGE_CALLBACK_PREFIX,
    SLOT_DATES_PER_ROW,
    SLOT_PAGE_NEXT,
    SLOT_PAGE_PREV,
    SLOT_TIME_CALLBACK_PREFIX,
    SLOT_TIMES_PER_ROW,
)
from app.services.slots import DayAvailability
from app.utils.day_labels import format_day_label


def format_day_button_label(day: date, *, today: date) -> str:
    """Format a compact Ukrainian day label for slot date buttons."""
    return format_day_label(day, today=today)


def build_slot_dates_keyboard(
    days: list[DayAvailability],
    *,
    today: date,
    page: int,
    has_next_page: bool,
) -> InlineKeyboardMarkup:
    """Build keyboard with available booking dates."""
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for item in days:
        row.append(
            InlineKeyboardButton(
                text=format_day_button_label(item.day, today=today),
                callback_data=f"{SLOT_DATE_CALLBACK_PREFIX}{item.day.isoformat()}",
            ),
        )
        if len(row) == SLOT_DATES_PER_ROW:
            rows.append(row)
            row = []
    if row:
        rows.append(row)

    nav = build_pagination_row(
        page=page,
        has_next_page=has_next_page,
        prev_text=SLOT_PAGE_PREV,
        next_text=SLOT_PAGE_NEXT,
        callback_prefix=SLOT_DATE_PAGE_CALLBACK_PREFIX,
    )
    if nav:
        rows.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_slot_times_keyboard(slot_starts: list[datetime]) -> InlineKeyboardMarkup:
    """Build keyboard with available time slots for a day."""
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for slot in slot_starts:
        payload = f"{slot.strftime('%Y%m%d')}:{slot.strftime('%H%M')}"
        row.append(
            InlineKeyboardButton(
                text=slot.strftime("%H:%M"),
                callback_data=f"{SLOT_TIME_CALLBACK_PREFIX}{payload}",
            ),
        )
        if len(row) == SLOT_TIMES_PER_ROW:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows)
