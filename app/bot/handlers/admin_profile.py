from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.filters.admin import IsAdmin
from app.bot.flows.admin import show_admin_menu, show_admin_profile
from app.bot.keyboards.admin import build_admin_profile_back_keyboard
from app.bot.states.admin_profile import AdminProfileStates
from app.core.constants import (
    ADMIN_PROFILE_ADDRESS_PROMPT,
    ADMIN_PROFILE_ADDRESS_UPDATED,
    ADMIN_PROFILE_BACK,
    ADMIN_PROFILE_CHANGE_ADDRESS,
    ADMIN_PROFILE_CHANGE_INSTAGRAM,
    ADMIN_PROFILE_CHANGE_NAME,
    ADMIN_PROFILE_CHANGE_PHONE,
    ADMIN_PROFILE_CHANGE_VIBER,
    ADMIN_PROFILE_CLEAR_TOKEN,
    ADMIN_PROFILE_INSTAGRAM_PROMPT,
    ADMIN_PROFILE_INSTAGRAM_UPDATED,
    ADMIN_PROFILE_NAME_INVALID,
    ADMIN_PROFILE_NAME_PROMPT,
    ADMIN_PROFILE_NAME_UPDATED,
    ADMIN_PROFILE_PHONE_PROMPT,
    ADMIN_PROFILE_PHONE_UPDATED,
    ADMIN_PROFILE_VIBER_PROMPT,
    ADMIN_PROFILE_VIBER_UPDATED,
    QUESTIONNAIRE_PHONE_INVALID,
)
from app.exceptions.user import InvalidUserValueError
from app.services.appointments import AppointmentService
from app.services.contacts import MasterContactService
from app.services.users import UserService


router = Router(name="admin_profile")
router.message.filter(IsAdmin())


def _optional_text(raw: str) -> str | None:
    value = raw.strip()
    if not value or value == ADMIN_PROFILE_CLEAR_TOKEN:
        return None
    return value


@router.message(AdminProfileStates.menu, F.text == ADMIN_PROFILE_CHANGE_NAME)
async def profile_change_name(message: Message, state: FSMContext) -> None:
    """Ask for a new master name."""
    await state.set_state(AdminProfileStates.edit_name)
    await message.answer(
        ADMIN_PROFILE_NAME_PROMPT,
        reply_markup=build_admin_profile_back_keyboard(),
    )


@router.message(AdminProfileStates.menu, F.text == ADMIN_PROFILE_CHANGE_PHONE)
async def profile_change_phone(message: Message, state: FSMContext) -> None:
    """Ask for a new master phone."""
    await state.set_state(AdminProfileStates.edit_phone)
    await message.answer(
        ADMIN_PROFILE_PHONE_PROMPT,
        reply_markup=build_admin_profile_back_keyboard(),
    )


@router.message(AdminProfileStates.menu, F.text == ADMIN_PROFILE_CHANGE_ADDRESS)
async def profile_change_address(message: Message, state: FSMContext) -> None:
    """Ask for a new master address."""
    await state.set_state(AdminProfileStates.edit_address)
    await message.answer(
        ADMIN_PROFILE_ADDRESS_PROMPT,
        reply_markup=build_admin_profile_back_keyboard(),
    )


@router.message(AdminProfileStates.menu, F.text == ADMIN_PROFILE_CHANGE_INSTAGRAM)
async def profile_change_instagram(message: Message, state: FSMContext) -> None:
    """Ask for a new Instagram value."""
    await state.set_state(AdminProfileStates.edit_instagram)
    await message.answer(
        ADMIN_PROFILE_INSTAGRAM_PROMPT,
        reply_markup=build_admin_profile_back_keyboard(),
    )


@router.message(AdminProfileStates.menu, F.text == ADMIN_PROFILE_CHANGE_VIBER)
async def profile_change_viber(message: Message, state: FSMContext) -> None:
    """Ask for a new Viber value."""
    await state.set_state(AdminProfileStates.edit_viber)
    await message.answer(
        ADMIN_PROFILE_VIBER_PROMPT,
        reply_markup=build_admin_profile_back_keyboard(),
    )


@router.message(AdminProfileStates.menu, F.text == ADMIN_PROFILE_BACK)
async def profile_back(
    message: Message,
    state: FSMContext,
    appointment_service: AppointmentService,
) -> None:
    """Return from profile submenu to the admin main menu."""
    await show_admin_menu(
        message,
        appointment_service=appointment_service,
        state=state,
    )


@router.message(AdminProfileStates.edit_name, F.text == ADMIN_PROFILE_BACK)
@router.message(AdminProfileStates.edit_phone, F.text == ADMIN_PROFILE_BACK)
@router.message(AdminProfileStates.edit_address, F.text == ADMIN_PROFILE_BACK)
@router.message(AdminProfileStates.edit_instagram, F.text == ADMIN_PROFILE_BACK)
@router.message(AdminProfileStates.edit_viber, F.text == ADMIN_PROFILE_BACK)
async def profile_edit_back(
    message: Message,
    state: FSMContext,
    master_contact_service: MasterContactService,
) -> None:
    """Cancel field edit and return to profile submenu."""
    await show_admin_profile(
        message,
        state=state,
        master_contact_service=master_contact_service,
    )


@router.message(AdminProfileStates.edit_name, F.text)
async def profile_save_name(
    message: Message,
    state: FSMContext,
    master_contact_service: MasterContactService,
) -> None:
    """Validate and save master name."""
    name = (message.text or "").strip()
    if not name or name == ADMIN_PROFILE_CLEAR_TOKEN:
        await message.answer(ADMIN_PROFILE_NAME_INVALID)
        return

    await master_contact_service.update_name(name=name)
    await message.answer(ADMIN_PROFILE_NAME_UPDATED)
    await show_admin_profile(
        message,
        state=state,
        master_contact_service=master_contact_service,
    )


@router.message(AdminProfileStates.edit_phone, F.text)
async def profile_save_phone(
    message: Message,
    state: FSMContext,
    master_contact_service: MasterContactService,
    user_service: UserService,
) -> None:
    """Validate and save master phone."""
    try:
        phone = user_service.parse_phone(message.text or "")
    except InvalidUserValueError:
        await message.answer(QUESTIONNAIRE_PHONE_INVALID)
        return

    await master_contact_service.update_phone(phone=phone)
    await message.answer(ADMIN_PROFILE_PHONE_UPDATED)
    await show_admin_profile(
        message,
        state=state,
        master_contact_service=master_contact_service,
    )


@router.message(AdminProfileStates.edit_address, F.text)
async def profile_save_address(
    message: Message,
    state: FSMContext,
    master_contact_service: MasterContactService,
) -> None:
    """Save or clear master address."""
    await master_contact_service.update_address(
        address=_optional_text(message.text or ""),
    )
    await message.answer(ADMIN_PROFILE_ADDRESS_UPDATED)
    await show_admin_profile(
        message,
        state=state,
        master_contact_service=master_contact_service,
    )


@router.message(AdminProfileStates.edit_instagram, F.text)
async def profile_save_instagram(
    message: Message,
    state: FSMContext,
    master_contact_service: MasterContactService,
) -> None:
    """Save or clear Instagram."""
    await master_contact_service.update_instagram(
        instagram=_optional_text(message.text or ""),
    )
    await message.answer(ADMIN_PROFILE_INSTAGRAM_UPDATED)
    await show_admin_profile(
        message,
        state=state,
        master_contact_service=master_contact_service,
    )


@router.message(AdminProfileStates.edit_viber, F.text)
async def profile_save_viber(
    message: Message,
    state: FSMContext,
    master_contact_service: MasterContactService,
) -> None:
    """Save or clear Viber."""
    await master_contact_service.update_viber(
        viber=_optional_text(message.text or ""),
    )
    await message.answer(ADMIN_PROFILE_VIBER_UPDATED)
    await show_admin_profile(
        message,
        state=state,
        master_contact_service=master_contact_service,
    )
