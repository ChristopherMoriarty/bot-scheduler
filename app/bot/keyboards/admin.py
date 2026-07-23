from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from app.core.constants import (
    ADMIN_MENU_APPOINTMENTS,
    ADMIN_MENU_CLIENTS,
    ADMIN_MENU_FINANCE,
    ADMIN_MENU_FREE_SLOTS,
    ADMIN_MENU_OFFERS,
    ADMIN_MENU_PROFILE,
    ADMIN_MENU_SCHEDULE,
    ADMIN_PROFILE_BACK,
    ADMIN_PROFILE_CHANGE_ADDRESS,
    ADMIN_PROFILE_CHANGE_INSTAGRAM,
    ADMIN_PROFILE_CHANGE_NAME,
    ADMIN_PROFILE_CHANGE_PHONE,
    ADMIN_PROFILE_CHANGE_VIBER,
)


def build_admin_menu_keyboard() -> ReplyKeyboardMarkup:
    """Build 2-column admin reply keyboard with profile at the bottom."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=ADMIN_MENU_SCHEDULE),
                KeyboardButton(text=ADMIN_MENU_FREE_SLOTS),
            ],
            [
                KeyboardButton(text=ADMIN_MENU_CLIENTS),
                KeyboardButton(text=ADMIN_MENU_FINANCE),
            ],
            [
                KeyboardButton(text=ADMIN_MENU_APPOINTMENTS),
                KeyboardButton(text=ADMIN_MENU_OFFERS),
            ],
            [KeyboardButton(text=ADMIN_MENU_PROFILE)],
        ],
        resize_keyboard=True,
    )


def build_admin_profile_keyboard() -> ReplyKeyboardMarkup:
    """Build reply keyboard for editing master profile fields."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=ADMIN_PROFILE_CHANGE_NAME)],
            [KeyboardButton(text=ADMIN_PROFILE_CHANGE_PHONE)],
            [KeyboardButton(text=ADMIN_PROFILE_CHANGE_ADDRESS)],
            [KeyboardButton(text=ADMIN_PROFILE_CHANGE_INSTAGRAM)],
            [KeyboardButton(text=ADMIN_PROFILE_CHANGE_VIBER)],
            [KeyboardButton(text=ADMIN_PROFILE_BACK)],
        ],
        resize_keyboard=True,
    )


def build_admin_profile_back_keyboard() -> ReplyKeyboardMarkup:
    """Build reply keyboard with only back while editing a field."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=ADMIN_PROFILE_BACK)]],
        resize_keyboard=True,
    )
