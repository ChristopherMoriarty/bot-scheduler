from datetime import date, datetime

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.bot.keyboards.pagination import build_pagination_row
from app.core.constants import (
    ADMIN_FREE_SLOTS_BACK_DAYS,
    ADMIN_FREE_SLOTS_BACK_DAYS_CALLBACK,
    ADMIN_FREE_SLOTS_COUNT_FEW,
    ADMIN_FREE_SLOTS_COUNT_MANY,
    ADMIN_FREE_SLOTS_COUNT_ONE,
    ADMIN_FREE_SLOTS_DAY_BUTTON,
    ADMIN_FREE_SLOTS_DAY_CALLBACK_PREFIX,
    ADMIN_FREE_SLOTS_DAY_PAGE_CALLBACK_PREFIX,
    ADMIN_FREE_SLOTS_NOOP_CALLBACK_PREFIX,
    ADMIN_FREE_SLOTS_PAGE_NEXT,
    ADMIN_FREE_SLOTS_PAGE_PREV,
    ADMIN_FREE_SLOTS_TIMES_PER_ROW,
)
from app.services.slots import DayAvailability
from app.utils.day_labels import format_day_label
from app.utils.ua_plural import format_ua_count


def format_free_slots_count(count: int) -> str:
    """Ukrainian plural label for free slot counts."""
    return format_ua_count(
        count,
        one=ADMIN_FREE_SLOTS_COUNT_ONE,
        few=ADMIN_FREE_SLOTS_COUNT_FEW,
        many=ADMIN_FREE_SLOTS_COUNT_MANY,
    )


def format_free_slots_day_label(day: date, *, today: date) -> str:
    """Compact day label for free-slots buttons."""
    return format_day_label(day, today=today)


def build_free_slots_days_keyboard(
    days: list[DayAvailability],
    *,
    page: int,
    has_next_page: bool,
    today: date,
) -> InlineKeyboardMarkup:
    """Build inline keyboard with days and free-slot counts."""
    rows = [
        [
            InlineKeyboardButton(
                text=ADMIN_FREE_SLOTS_DAY_BUTTON.format(
                    day_label=format_free_slots_day_label(item.day, today=today),
                    count_label=format_free_slots_count(len(item.slot_starts)),
                ),
                callback_data=(f"{ADMIN_FREE_SLOTS_DAY_CALLBACK_PREFIX}{item.day.isoformat()}"),
            ),
        ]
        for item in days
    ]
    nav = build_pagination_row(
        page=page,
        has_next_page=has_next_page,
        prev_text=ADMIN_FREE_SLOTS_PAGE_PREV,
        next_text=ADMIN_FREE_SLOTS_PAGE_NEXT,
        callback_prefix=ADMIN_FREE_SLOTS_DAY_PAGE_CALLBACK_PREFIX,
    )
    if nav:
        rows.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_free_slots_times_keyboard(slot_starts: list[datetime]) -> InlineKeyboardMarkup:
    """Build inline keyboard with free times and back to days."""
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for slot in slot_starts:
        row.append(
            InlineKeyboardButton(
                text=slot.strftime("%H:%M"),
                callback_data=(f"{ADMIN_FREE_SLOTS_NOOP_CALLBACK_PREFIX}{slot.strftime('%H%M')}"),
            ),
        )
        if len(row) == ADMIN_FREE_SLOTS_TIMES_PER_ROW:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append(
        [
            InlineKeyboardButton(
                text=ADMIN_FREE_SLOTS_BACK_DAYS,
                callback_data=ADMIN_FREE_SLOTS_BACK_DAYS_CALLBACK,
            ),
        ],
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
