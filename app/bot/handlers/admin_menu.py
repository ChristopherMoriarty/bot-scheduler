from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.filters.admin import IsAdmin
from app.bot.flows.admin import show_admin_menu, show_admin_profile
from app.core.constants import ADMIN_MENU_PROFILE
from app.services.appointments import AppointmentService
from app.services.contacts import MasterContactService


router = Router(name="admin_menu")
router.message.filter(IsAdmin())


@router.message(Command("admin"))
async def cmd_admin(
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Open the admin panel menu."""
    await show_admin_menu(
        message,
        appointment_service=appointment_service,
        state=state,
    )


@router.message(F.text == ADMIN_MENU_PROFILE)
async def menu_profile(
    message: Message,
    state: FSMContext,
    master_contact_service: MasterContactService,
) -> None:
    """Open master profile edit submenu."""
    await show_admin_profile(
        message,
        state=state,
        master_contact_service=master_contact_service,
    )
