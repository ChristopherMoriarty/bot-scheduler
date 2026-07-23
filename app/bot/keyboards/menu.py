from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

from app.core.constants import (
    MENU_BOOK,
    MENU_CONTACTS,
    MENU_MY_APPOINTMENTS,
    MENU_PROFILE,
    MENU_PROFILE_BACK,
    MENU_PROFILE_CHANGE_NAME,
    MENU_PROFILE_CHANGE_PHONE,
    QUESTIONNAIRE_PHONE_SHARE_BUTTON,
)


def build_client_menu_keyboard() -> ReplyKeyboardMarkup:
    """Build persistent reply keyboard for registered clients."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=MENU_BOOK),
                KeyboardButton(text=MENU_PROFILE),
            ],
            [
                KeyboardButton(text=MENU_MY_APPOINTMENTS),
                KeyboardButton(text=MENU_CONTACTS),
            ],
        ],
        resize_keyboard=True,
    )


def build_profile_menu_keyboard() -> ReplyKeyboardMarkup:
    """Build reply keyboard for profile management."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=MENU_PROFILE_CHANGE_NAME)],
            [KeyboardButton(text=MENU_PROFILE_CHANGE_PHONE)],
            [KeyboardButton(text=MENU_PROFILE_BACK)],
        ],
        resize_keyboard=True,
    )


def build_profile_phone_keyboard() -> ReplyKeyboardMarkup:
    """Build reply keyboard for profile phone update."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text=QUESTIONNAIRE_PHONE_SHARE_BUTTON,
                    request_contact=True,
                ),
            ],
            [KeyboardButton(text=MENU_PROFILE_BACK)],
        ],
        resize_keyboard=True,
    )
