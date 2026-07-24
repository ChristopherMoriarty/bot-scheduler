from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.bot.keyboards.pagination import build_pagination_row
from app.core.constants import (
    ADMIN_CLIENTS_BACK,
    ADMIN_CLIENTS_BACK_CALLBACK,
    ADMIN_CLIENTS_DELETE,
    ADMIN_CLIENTS_DELETE_CALLBACK_PREFIX,
    ADMIN_CLIENTS_DELETE_CONFIRM_CALLBACK_PREFIX,
    ADMIN_CLIENTS_DELETE_NO,
    ADMIN_CLIENTS_DELETE_NO_KEY,
    ADMIN_CLIENTS_DELETE_YES,
    ADMIN_CLIENTS_DELETE_YES_KEY,
    ADMIN_CLIENTS_PAGE_CALLBACK_PREFIX,
    ADMIN_CLIENTS_PAGE_NEXT,
    ADMIN_CLIENTS_PAGE_PREV,
    ADMIN_CLIENTS_VIEW_CALLBACK_PREFIX,
)
from app.repositories.user_repository import ClientWithAppointmentsCount
from app.services.users import UserService


def build_clients_list_keyboard(
    clients: list[ClientWithAppointmentsCount],
    *,
    user_service: UserService,
    page: int,
    has_next_page: bool,
) -> InlineKeyboardMarkup:
    """Build paginated inline keyboard for admin clients list."""
    rows = [
        [
            InlineKeyboardButton(
                text=user_service.format_client_button(item),
                callback_data=f"{ADMIN_CLIENTS_VIEW_CALLBACK_PREFIX}{item.user.id}",
            ),
        ]
        for item in clients
    ]
    nav = build_pagination_row(
        page=page,
        has_next_page=has_next_page,
        prev_text=ADMIN_CLIENTS_PAGE_PREV,
        next_text=ADMIN_CLIENTS_PAGE_NEXT,
        callback_prefix=ADMIN_CLIENTS_PAGE_CALLBACK_PREFIX,
    )
    if nav:
        rows.append(nav)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_client_details_keyboard(*, user_id: int) -> InlineKeyboardMarkup:
    """Build actions for a client details card."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=ADMIN_CLIENTS_DELETE,
                    callback_data=f"{ADMIN_CLIENTS_DELETE_CALLBACK_PREFIX}{user_id}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=ADMIN_CLIENTS_BACK,
                    callback_data=ADMIN_CLIENTS_BACK_CALLBACK,
                ),
            ],
        ],
    )


def build_client_delete_confirm_keyboard(*, user_id: int) -> InlineKeyboardMarkup:
    """Build yes/no confirmation for deleting a client."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=ADMIN_CLIENTS_DELETE_YES,
                    callback_data=(
                        f"{ADMIN_CLIENTS_DELETE_CONFIRM_CALLBACK_PREFIX}{user_id}:{ADMIN_CLIENTS_DELETE_YES_KEY}"
                    ),
                ),
            ],
            [
                InlineKeyboardButton(
                    text=ADMIN_CLIENTS_DELETE_NO,
                    callback_data=(
                        f"{ADMIN_CLIENTS_DELETE_CONFIRM_CALLBACK_PREFIX}{user_id}:{ADMIN_CLIENTS_DELETE_NO_KEY}"
                    ),
                ),
            ],
        ],
    )
