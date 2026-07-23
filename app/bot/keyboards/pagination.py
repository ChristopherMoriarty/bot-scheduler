"""Shared inline keyboard pagination helpers."""

from aiogram.types import InlineKeyboardButton


def build_pagination_row(
    *,
    page: int,
    has_next_page: bool,
    prev_text: str,
    next_text: str,
    callback_prefix: str,
) -> list[InlineKeyboardButton]:
    """Build a prev/next row when either navigation button is needed."""
    row: list[InlineKeyboardButton] = []
    if page > 0:
        row.append(
            InlineKeyboardButton(
                text=prev_text,
                callback_data=f"{callback_prefix}{page - 1}",
            ),
        )
    if has_next_page:
        row.append(
            InlineKeyboardButton(
                text=next_text,
                callback_data=f"{callback_prefix}{page + 1}",
            ),
        )
    return row
