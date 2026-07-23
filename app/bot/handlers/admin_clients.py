from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.callbacks.parsers import parse_int_suffix
from app.bot.filters.admin import IsAdmin
from app.bot.flows.admin_clients import show_client_details, show_clients_list
from app.bot.states.admin_clients import AdminClientsStates
from app.core.constants import (
    ADMIN_CLIENTS_BACK_CALLBACK,
    ADMIN_CLIENTS_PAGE_CALLBACK_PREFIX,
    ADMIN_CLIENTS_VIEW_CALLBACK_PREFIX,
    ADMIN_MENU_CLIENTS,
    INVALID_ID_ALERT,
    INVALID_PAGE_ALERT,
)
from app.services.appointments import AppointmentService
from app.services.users import UserService


router = Router(name="admin_clients")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(F.text == ADMIN_MENU_CLIENTS)
async def menu_clients(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    """Open paginated admin clients list."""
    await state.clear()
    await show_clients_list(
        message=message,
        state=state,
        user_service=user_service,
    )


@router.callback_query(
    AdminClientsStates.list,
    F.data.startswith(ADMIN_CLIENTS_PAGE_CALLBACK_PREFIX),
)
async def callback_clients_page(
    callback: CallbackQuery,
    state: FSMContext,
    user_service: UserService,
) -> None:
    """Paginate the admin clients list."""
    try:
        page = parse_int_suffix(
            callback.data or "",
            prefix=ADMIN_CLIENTS_PAGE_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_PAGE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_clients_list(
        message=callback.message,
        state=state,
        user_service=user_service,
        page=max(page, 0),
        edit=True,
    )


@router.callback_query(
    AdminClientsStates.list,
    F.data.startswith(ADMIN_CLIENTS_VIEW_CALLBACK_PREFIX),
)
async def callback_client_view(
    callback: CallbackQuery,
    state: FSMContext,
    user_service: UserService,
    appointment_service: AppointmentService,
) -> None:
    """Open full client details from the list."""
    try:
        user_id = parse_int_suffix(
            callback.data or "",
            prefix=ADMIN_CLIENTS_VIEW_CALLBACK_PREFIX,
        )
    except ValueError:
        await callback.answer(INVALID_ID_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    await show_client_details(
        message=callback.message,
        state=state,
        user_service=user_service,
        appointment_service=appointment_service,
        user_id=user_id,
    )


@router.callback_query(
    AdminClientsStates.details,
    F.data == ADMIN_CLIENTS_BACK_CALLBACK,
)
async def callback_clients_back(
    callback: CallbackQuery,
    state: FSMContext,
    user_service: UserService,
) -> None:
    """Return from client details to the clients list."""
    await callback.answer()
    if not isinstance(callback.message, Message):
        return
    data = await state.get_data()
    page = int(data.get("clients_page") or 0)
    await show_clients_list(
        message=callback.message,
        state=state,
        user_service=user_service,
        page=page,
        edit=True,
    )
