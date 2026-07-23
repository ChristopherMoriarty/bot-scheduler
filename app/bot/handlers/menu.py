from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.bot.flows.booking import start_booking_flow
from app.bot.flows.my_appointments import show_appointments_list
from app.bot.keyboards.menu import (
    build_client_menu_keyboard,
    build_profile_menu_keyboard,
    build_profile_phone_keyboard,
)
from app.bot.states.profile import ProfileStates
from app.core.constants import (
    MENU_BOOK,
    MENU_CONTACTS,
    MENU_CONTACTS_EMPTY,
    MENU_MY_APPOINTMENTS,
    MENU_PROFILE,
    MENU_PROFILE_BACK,
    MENU_PROFILE_CHANGE_NAME,
    MENU_PROFILE_CHANGE_PHONE,
    MENU_PROFILE_NAME_PROMPT,
    MENU_PROFILE_NAME_UPDATED,
    MENU_PROFILE_PHONE_PROMPT,
    MENU_PROFILE_PHONE_UPDATED,
    MENU_PROFILE_TEXT,
    MENU_PROMPT,
    QUESTIONNAIRE_NAME_INVALID,
    QUESTIONNAIRE_PHONE_FOREIGN_CONTACT,
    QUESTIONNAIRE_PHONE_INVALID,
)
from app.exceptions.contact import MasterContactNotFoundError
from app.exceptions.user import InvalidUserValueError
from app.services.appointments import AppointmentService
from app.services.contacts import MasterContactService
from app.services.questionnaire import QuestionnaireService
from app.services.users import UserService


router = Router(name="menu")


async def show_client_menu(message: Message, *, text: str = MENU_PROMPT) -> None:
    """Send the main client menu keyboard."""
    await message.answer(text, reply_markup=build_client_menu_keyboard())


async def _show_profile(
    message: Message,
    user_service: UserService,
    state: FSMContext,
) -> None:
    """Show profile details and profile submenu."""
    if message.from_user is None:
        return

    user = await user_service.get_or_create_from_telegram(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
    )
    await state.set_state(ProfileStates.menu)
    await message.answer(
        MENU_PROFILE_TEXT.format(
            name=user.name or "—",
            phone=user.phone or "—",
        ),
        reply_markup=build_profile_menu_keyboard(),
    )


@router.message(F.text == MENU_BOOK)
async def menu_book(
    message: Message,
    state: FSMContext,
    user_service: UserService,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Start booking; interrupts any in-progress FSM flow."""
    if message.from_user is None:
        return

    user = await user_service.get_or_create_from_telegram(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
    )
    await state.clear()
    await start_booking_flow(
        message=message,
        state=state,
        questionnaire_service=questionnaire_service,
        user=user,
    )


@router.message(F.text == MENU_MY_APPOINTMENTS)
async def menu_my_appointments(
    message: Message,
    state: FSMContext,
    user_service: UserService,
    appointment_service: AppointmentService,
) -> None:
    """Show upcoming appointments; interrupts any in-progress FSM flow."""
    if message.from_user is None:
        return

    user = await user_service.get_or_create_from_telegram(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
    )
    await state.clear()
    await show_appointments_list(
        message=message,
        state=state,
        appointment_service=appointment_service,
        user_id=user.id,
    )


@router.message(F.text == MENU_PROFILE)
async def menu_profile(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    """Open profile; interrupts any in-progress FSM flow."""
    await state.clear()
    await _show_profile(message, user_service, state)


@router.message(F.text == MENU_CONTACTS)
async def menu_contacts(
    message: Message,
    state: FSMContext,
    master_contact_service: MasterContactService,
) -> None:
    """Show master contacts; interrupts any in-progress FSM flow."""
    await state.clear()
    try:
        contact = await master_contact_service.get()
        text = master_contact_service.format_message(contact)
    except MasterContactNotFoundError:
        text = MENU_CONTACTS_EMPTY
    await message.answer(text, reply_markup=build_client_menu_keyboard())


@router.message(ProfileStates.menu, F.text == MENU_PROFILE_CHANGE_NAME)
async def profile_change_name(message: Message, state: FSMContext) -> None:
    """Ask for a new display name."""
    await state.set_state(ProfileStates.edit_name)
    await message.answer(MENU_PROFILE_NAME_PROMPT)


@router.message(ProfileStates.menu, F.text == MENU_PROFILE_CHANGE_PHONE)
async def profile_change_phone(message: Message, state: FSMContext) -> None:
    """Ask for a new phone number."""
    await state.set_state(ProfileStates.edit_phone)
    await message.answer(
        MENU_PROFILE_PHONE_PROMPT,
        reply_markup=build_profile_phone_keyboard(),
    )


@router.message(ProfileStates.menu, F.text == MENU_PROFILE_BACK)
async def profile_back(message: Message, state: FSMContext) -> None:
    """Return from profile submenu to the main client menu."""
    await state.clear()
    await show_client_menu(message)


@router.message(ProfileStates.edit_name, F.text == MENU_PROFILE_BACK)
@router.message(ProfileStates.edit_phone, F.text == MENU_PROFILE_BACK)
async def profile_edit_back(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    """Cancel profile field edit and return to profile submenu."""
    await _show_profile(message, user_service, state)


@router.message(ProfileStates.edit_name, F.text)
async def profile_save_name(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    """Validate and save a new client name."""
    if message.from_user is None:
        return

    try:
        name = user_service.parse_name(message.text or "")
    except InvalidUserValueError:
        await message.answer(QUESTIONNAIRE_NAME_INVALID)
        return

    user = await user_service.get_or_create_from_telegram(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
    )
    await user_service.update_name(user, name=name)
    await message.answer(MENU_PROFILE_NAME_UPDATED)
    await _show_profile(message, user_service, state)


@router.message(ProfileStates.edit_phone, F.contact)
async def profile_save_phone_contact(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    """Save phone number from a shared Telegram contact."""
    contact = message.contact
    if contact is None or not contact.phone_number:
        await message.answer(QUESTIONNAIRE_PHONE_INVALID)
        return

    if message.from_user is not None and contact.user_id is not None and contact.user_id != message.from_user.id:
        await message.answer(QUESTIONNAIRE_PHONE_FOREIGN_CONTACT)
        return

    await _save_profile_phone(
        message=message,
        state=state,
        user_service=user_service,
        raw_phone=contact.phone_number,
    )


@router.message(ProfileStates.edit_phone, F.text)
async def profile_save_phone_text(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    """Save phone number entered manually."""
    await _save_profile_phone(
        message=message,
        state=state,
        user_service=user_service,
        raw_phone=message.text or "",
    )


async def _save_profile_phone(
    *,
    message: Message,
    state: FSMContext,
    user_service: UserService,
    raw_phone: str,
) -> None:
    if message.from_user is None:
        return

    try:
        phone = user_service.parse_phone(raw_phone)
    except InvalidUserValueError:
        await message.answer(QUESTIONNAIRE_PHONE_INVALID)
        return

    user = await user_service.get_or_create_from_telegram(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
    )
    await user_service.update_phone(user, phone=phone)
    await message.answer(MENU_PROFILE_PHONE_UPDATED)
    await _show_profile(message, user_service, state)
