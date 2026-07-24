from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.keyboards.admin_clients import (
    build_client_delete_confirm_keyboard,
    build_client_details_keyboard,
    build_clients_list_keyboard,
)
from app.bot.states.admin_clients import AdminClientsStates
from app.core.constants import (
    ADMIN_CLIENTS_DELETE_CONFIRM,
    ADMIN_CLIENTS_EMPTY,
    ADMIN_CLIENTS_NOT_FOUND,
    ADMIN_CLIENTS_PER_PAGE,
    ADMIN_CLIENTS_TITLE,
    ADMIN_CLIENTS_UNKNOWN_NAME,
)
from app.exceptions.user import UserNotFoundError
from app.services.appointments import AppointmentService
from app.services.users import UserService


async def show_clients_list(
    *,
    message: Message,
    state: FSMContext,
    user_service: UserService,
    page: int = 0,
    edit: bool = False,
) -> None:
    """Show a paginated list of clients with appointment counts."""
    clients, has_next = await user_service.list_clients(
        page=max(page, 0),
        page_size=ADMIN_CLIENTS_PER_PAGE,
    )
    await state.set_state(AdminClientsStates.list)
    await state.update_data(clients_page=page, clients_user_id=None)

    if not clients and page == 0:
        text = ADMIN_CLIENTS_EMPTY
        if edit:
            await message.edit_text(text)
        else:
            await message.answer(text)
        return

    keyboard = build_clients_list_keyboard(
        clients,
        user_service=user_service,
        page=max(page, 0),
        has_next_page=has_next,
    )
    if edit:
        await message.edit_text(ADMIN_CLIENTS_TITLE, reply_markup=keyboard)
    else:
        await message.answer(ADMIN_CLIENTS_TITLE, reply_markup=keyboard)


async def show_client_details(
    *,
    message: Message,
    state: FSMContext,
    user_service: UserService,
    appointment_service: AppointmentService,
    user_id: int,
) -> None:
    """Show full client profile with upcoming and past appointments."""
    try:
        user = await user_service.get_by_id(user_id=user_id)
    except UserNotFoundError:
        await message.edit_text(ADMIN_CLIENTS_NOT_FOUND)
        return

    appointments = await appointment_service.list_for_user(user_id=user.id)
    text = appointment_service.format_admin_client_details(user, appointments)
    await state.set_state(AdminClientsStates.details)
    await state.update_data(clients_user_id=user.id)
    await message.edit_text(
        text,
        reply_markup=build_client_details_keyboard(user_id=user.id),
    )


async def show_client_delete_confirm(
    *,
    message: Message,
    state: FSMContext,
    user_service: UserService,
    user_id: int,
) -> None:
    """Ask for confirmation before deleting a client."""
    try:
        user = await user_service.get_by_id(user_id=user_id)
    except UserNotFoundError:
        await message.edit_text(ADMIN_CLIENTS_NOT_FOUND)
        return

    await state.set_state(AdminClientsStates.confirm_delete)
    await state.update_data(clients_user_id=user.id)
    await message.edit_text(
        ADMIN_CLIENTS_DELETE_CONFIRM.format(
            name=user.name or ADMIN_CLIENTS_UNKNOWN_NAME,
        ),
        reply_markup=build_client_delete_confirm_keyboard(user_id=user.id),
    )
