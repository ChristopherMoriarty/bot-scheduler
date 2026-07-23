from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from app.core.constants import (
    ADMIN_OFFERS_ADD_CALLBACK_PREFIX,
    ADMIN_OFFERS_ADD_EXTRA,
    ADMIN_OFFERS_ADD_MAIN,
    ADMIN_OFFERS_BACK,
    ADMIN_OFFER_DELETE_BUTTON,
    OFFER_DELETE_CALLBACK_PREFIX,
    OFFER_TYPE_EXTRA,
    OFFER_TYPE_MAIN,
)
from app.models.offer import Offer


def build_offers_back_keyboard() -> ReplyKeyboardMarkup:
    """Build reply keyboard with only back while adding an offer."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=ADMIN_OFFERS_BACK)]],
        resize_keyboard=True,
    )


def build_offers_panel_keyboard(offers: list[Offer]) -> InlineKeyboardMarkup:
    """Build inline keyboard: add actions and optional delete rows."""
    rows: list[list[InlineKeyboardButton]] = [
        [
            InlineKeyboardButton(
                text=ADMIN_OFFERS_ADD_MAIN,
                callback_data=f"{ADMIN_OFFERS_ADD_CALLBACK_PREFIX}{OFFER_TYPE_MAIN}",
            ),
        ],
        [
            InlineKeyboardButton(
                text=ADMIN_OFFERS_ADD_EXTRA,
                callback_data=f"{ADMIN_OFFERS_ADD_CALLBACK_PREFIX}{OFFER_TYPE_EXTRA}",
            ),
        ],
    ]
    rows.extend(
        [
            [
                InlineKeyboardButton(
                    text=ADMIN_OFFER_DELETE_BUTTON.format(
                        offer_id=offer.id,
                        offer_name=offer.name,
                    ),
                    callback_data=f"{OFFER_DELETE_CALLBACK_PREFIX}{offer.id}",
                ),
            ]
            for offer in offers
        ],
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
