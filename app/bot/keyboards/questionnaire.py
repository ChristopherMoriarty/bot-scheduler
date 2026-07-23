from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from app.core.constants import (
    EXTRA_NEEDED_CALLBACK_PREFIX,
    EXTRA_NEEDED_NO,
    EXTRA_NEEDED_YES,
    EXTRA_OFFER_SELECT_CALLBACK_PREFIX,
    EXTRA_OFFER_SELECT_DONE_CALLBACK,
    OFFER_BUTTON,
    OFFER_DONE_BUTTON,
    OFFER_SELECT_CALLBACK_PREFIX,
    OFFER_SELECT_DONE_CALLBACK,
    QUESTIONNAIRE_CONFIRM_CALLBACK_PREFIX,
    QUESTIONNAIRE_CONFIRM_NO,
    QUESTIONNAIRE_CONFIRM_NO_BUTTON,
    QUESTIONNAIRE_CONFIRM_YES,
    QUESTIONNAIRE_CONFIRM_YES_BUTTON,
    QUESTIONNAIRE_EDIT_CALLBACK_PREFIX,
    QUESTIONNAIRE_EDIT_EXTRAS,
    QUESTIONNAIRE_EDIT_EXTRAS_BUTTON,
    QUESTIONNAIRE_EDIT_OFFERS,
    QUESTIONNAIRE_EDIT_OFFERS_BUTTON,
    QUESTIONNAIRE_EDIT_TIME,
    QUESTIONNAIRE_EDIT_TIME_BUTTON,
    QUESTIONNAIRE_NO_BUTTON,
    QUESTIONNAIRE_PHONE_SHARE_BUTTON,
    QUESTIONNAIRE_YES_BUTTON,
)
from app.models.offer import Offer


def _build_multi_select_keyboard(
    *,
    offers: list[Offer],
    selected_ids: set[int],
    select_prefix: str,
    done_callback: str,
) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for offer in offers:
        mark = "✅ " if offer.id in selected_ids else ""
        rows.append(
            [
                InlineKeyboardButton(
                    text=OFFER_BUTTON.format(
                        mark=mark,
                        name=offer.name,
                        price=offer.price,
                    ),
                    callback_data=f"{select_prefix}{offer.id}",
                ),
            ],
        )
    rows.append(
        [InlineKeyboardButton(text=OFFER_DONE_BUTTON, callback_data=done_callback)],
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_offer_choice_keyboard(
    offers: list[Offer],
    selected_ids: list[int] | None = None,
) -> InlineKeyboardMarkup:
    """Build multi-select keyboard for main offers."""
    return _build_multi_select_keyboard(
        offers=offers,
        selected_ids=set(selected_ids or []),
        select_prefix=OFFER_SELECT_CALLBACK_PREFIX,
        done_callback=OFFER_SELECT_DONE_CALLBACK,
    )


def build_extra_needed_keyboard() -> InlineKeyboardMarkup:
    """Build Yes/No keyboard for extra services question."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=QUESTIONNAIRE_YES_BUTTON,
                    callback_data=f"{EXTRA_NEEDED_CALLBACK_PREFIX}{EXTRA_NEEDED_YES}",
                ),
                InlineKeyboardButton(
                    text=QUESTIONNAIRE_NO_BUTTON,
                    callback_data=f"{EXTRA_NEEDED_CALLBACK_PREFIX}{EXTRA_NEEDED_NO}",
                ),
            ],
        ],
    )


def build_extra_offer_choice_keyboard(
    offers: list[Offer],
    selected_ids: list[int] | None = None,
) -> InlineKeyboardMarkup:
    """Build multi-select keyboard for extra offers."""
    return _build_multi_select_keyboard(
        offers=offers,
        selected_ids=set(selected_ids or []),
        select_prefix=EXTRA_OFFER_SELECT_CALLBACK_PREFIX,
        done_callback=EXTRA_OFFER_SELECT_DONE_CALLBACK,
    )


def build_phone_request_keyboard() -> ReplyKeyboardMarkup:
    """Build reply keyboard with Telegram contact share button."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text=QUESTIONNAIRE_PHONE_SHARE_BUTTON,
                    request_contact=True,
                ),
            ],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def build_confirmation_keyboard() -> InlineKeyboardMarkup:
    """Build Yes/No keyboard for final questionnaire confirmation."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=QUESTIONNAIRE_CONFIRM_YES_BUTTON,
                    callback_data=(f"{QUESTIONNAIRE_CONFIRM_CALLBACK_PREFIX}{QUESTIONNAIRE_CONFIRM_YES}"),
                ),
                InlineKeyboardButton(
                    text=QUESTIONNAIRE_CONFIRM_NO_BUTTON,
                    callback_data=(f"{QUESTIONNAIRE_CONFIRM_CALLBACK_PREFIX}{QUESTIONNAIRE_CONFIRM_NO}"),
                ),
            ],
        ],
    )


def build_edit_choice_keyboard() -> InlineKeyboardMarkup:
    """Build menu for choosing what to change after confirmation reject."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=QUESTIONNAIRE_EDIT_TIME_BUTTON,
                    callback_data=(f"{QUESTIONNAIRE_EDIT_CALLBACK_PREFIX}{QUESTIONNAIRE_EDIT_TIME}"),
                ),
            ],
            [
                InlineKeyboardButton(
                    text=QUESTIONNAIRE_EDIT_OFFERS_BUTTON,
                    callback_data=(f"{QUESTIONNAIRE_EDIT_CALLBACK_PREFIX}{QUESTIONNAIRE_EDIT_OFFERS}"),
                ),
            ],
            [
                InlineKeyboardButton(
                    text=QUESTIONNAIRE_EDIT_EXTRAS_BUTTON,
                    callback_data=(f"{QUESTIONNAIRE_EDIT_CALLBACK_PREFIX}{QUESTIONNAIRE_EDIT_EXTRAS}"),
                ),
            ],
        ],
    )
