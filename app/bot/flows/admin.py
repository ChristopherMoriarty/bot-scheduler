from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.keyboards.admin import (
    build_admin_menu_keyboard,
    build_admin_profile_keyboard,
)
from app.bot.states.admin_profile import AdminProfileStates
from app.core.constants import (
    ADMIN_PROFILE_TITLE,
    MENU_CONTACTS_EMPTY,
)
from app.exceptions.contact import MasterContactNotFoundError
from app.services.appointments import AppointmentService
from app.services.contacts import MasterContactService
from app.utils.admin_greeting import build_admin_menu_greeting


async def show_admin_menu(
    message: Message,
    *,
    appointment_service: AppointmentService,
    state: FSMContext | None = None,
) -> None:
    """Show admin greeting, today count and menu keyboard."""
    if state is not None:
        await state.clear()
    today_count = await appointment_service.count_for_day()
    await message.answer(
        build_admin_menu_greeting(today_count=today_count),
        reply_markup=build_admin_menu_keyboard(),
    )


async def show_admin_profile(
    message: Message,
    *,
    state: FSMContext,
    master_contact_service: MasterContactService,
) -> None:
    """Show master profile details and edit submenu."""
    await state.set_state(AdminProfileStates.menu)
    try:
        contact = await master_contact_service.get()
        body = master_contact_service.format_message(contact)
    except MasterContactNotFoundError:
        body = MENU_CONTACTS_EMPTY
    await message.answer(
        f"{ADMIN_PROFILE_TITLE}\n\n{body}",
        reply_markup=build_admin_profile_keyboard(),
    )
