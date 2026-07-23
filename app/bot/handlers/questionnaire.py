from datetime import date, datetime
from zoneinfo import ZoneInfo

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

from app.bot.handlers.menu import show_client_menu
from app.bot.flows.offer_selection import (
    finish_extra_offers_or_alert,
    finish_main_offers_or_alert,
    handle_extra_needed,
    prompt_extra_needed,
    toggle_extra_offer,
    toggle_main_offer,
)
from app.bot.flows.slots import (
    collect_selected_offer_ids,
    parse_slot_time_payload,
    show_slot_times_for_day,
    start_slot_date_selection,
)
from app.bot.keyboards.questionnaire import (
    build_confirmation_keyboard,
    build_edit_choice_keyboard,
    build_extra_needed_keyboard,
    build_offer_choice_keyboard,
    build_phone_request_keyboard,
)
from app.bot.states.questionnaire import QuestionnaireStates
from app.core.constants import (
    EXTRA_NEEDED_CALLBACK_PREFIX,
    EXTRA_OFFER_SELECT_CALLBACK_PREFIX,
    EXTRA_OFFER_SELECT_DONE_CALLBACK,
    OFFER_SELECT_CALLBACK_PREFIX,
    OFFER_SELECT_DONE_CALLBACK,
    INVALID_CHOICE_ALERT,
    INVALID_DATE_ALERT,
    INVALID_PAGE_ALERT,
    INVALID_TIME_ALERT,
    QUESTIONNAIRE_CONFIRM_CALLBACK_PREFIX,
    QUESTIONNAIRE_CONFIRM_INCOMPLETE,
    QUESTIONNAIRE_CONFIRM_NO,
    QUESTIONNAIRE_CONFIRM_SLOT_TAKEN,
    QUESTIONNAIRE_CONFIRM_SUCCESS,
    QUESTIONNAIRE_CONFIRM_YES,
    QUESTIONNAIRE_SELECTED_PREFIX,
    QUESTIONNAIRE_SELECTED_TIME,
    SLOT_TAKEN_ALERT,
    QUESTIONNAIRE_EDIT_CALLBACK_PREFIX,
    QUESTIONNAIRE_EDIT_EXTRAS,
    QUESTIONNAIRE_EDIT_OFFERS,
    QUESTIONNAIRE_EDIT_PROMPT,
    QUESTIONNAIRE_EDIT_TIME,
    QUESTIONNAIRE_EXTRA_NEEDED_PROMPT,
    QUESTIONNAIRE_NAME_ACCEPTED,
    QUESTIONNAIRE_NAME_INVALID,
    QUESTIONNAIRE_NAME_PROMPT,
    QUESTIONNAIRE_NO_EXTRA_OFFERS_TEXT,
    QUESTIONNAIRE_NO_OFFERS_TEXT,
    QUESTIONNAIRE_NO_SLOTS_FOR_DAY_TEXT,
    QUESTIONNAIRE_OFFER_PROMPT,
    QUESTIONNAIRE_PHONE_ACCEPTED,
    QUESTIONNAIRE_PHONE_FOREIGN_CONTACT,
    QUESTIONNAIRE_PHONE_INVALID,
    QUESTIONNAIRE_PHONE_PROMPT,
    SLOT_DATE_CALLBACK_PREFIX,
    SLOT_DATE_PAGE_CALLBACK_PREFIX,
    SLOT_TIME_CALLBACK_PREFIX,
)
from app.core.settings import settings
from app.exceptions.user import InvalidUserValueError
from app.services.appointments import AppointmentService
from app.services.notifications import AdminNotifyService, AppointmentNotifyKind
from app.services.questionnaire import QuestionnaireService
from app.services.slots import SlotService
from app.services.users import UserService


router = Router(name="questionnaire")


def _has_client_profile(data: dict) -> bool:
    return bool(data.get("client_name") and data.get("client_phone"))


async def _clear_slot_selection(state: FSMContext) -> None:
    await state.update_data(
        selected_slot_at=None,
        selected_slot_date=None,
        selected_duration_minutes=None,
    )


async def _show_confirmation(
    *,
    message: Message,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Show questionnaire summary and ask for final confirmation."""
    data = await state.get_data()
    name = data.get("client_name")
    phone = data.get("client_phone")
    slot_raw = data.get("selected_slot_at")
    duration = data.get("selected_duration_minutes")
    if not name or not phone or not slot_raw or duration is None:
        await message.answer(QUESTIONNAIRE_CONFIRM_INCOMPLETE)
        await state.clear()
        return

    summary = await questionnaire_service.format_confirmation_summary(
        name=name,
        phone=phone,
        slot_at=datetime.fromisoformat(slot_raw),
        duration_minutes=int(duration),
        main_offer_ids=list(data.get("selected_offer_ids") or []),
        extra_offer_ids=list(data.get("selected_extra_offer_ids") or []),
        timezone=settings.scheduler.timezone,
    )
    await state.set_state(QuestionnaireStates.confirm)
    await message.answer(summary, reply_markup=build_confirmation_keyboard())


async def _continue_after_services_change(
    *,
    message: Message,
    state: FSMContext,
    slot_service: SlotService,
    questionnaire_service: QuestionnaireService,
) -> None:
    """After offers/extras change: confirm if slot still fits, otherwise pick time."""
    data = await state.get_data()
    offer_ids = collect_selected_offer_ids(data)

    if not _has_client_profile(data):
        await start_slot_date_selection(
            message=message,
            state=state,
            slot_service=slot_service,
            offer_ids=offer_ids,
        )
        return

    duration = await slot_service.calculate_visit_duration_minutes(offer_ids)
    slot_raw = data.get("selected_slot_at")
    if slot_raw:
        selected_slot = datetime.fromisoformat(slot_raw)
        available = await slot_service.list_slots_for_day(
            day=selected_slot.date(),
            offer_ids=offer_ids,
        )
        if selected_slot in available:
            await state.update_data(selected_duration_minutes=duration)
            await _show_confirmation(
                message=message,
                state=state,
                questionnaire_service=questionnaire_service,
            )
            return

    await _clear_slot_selection(state)
    await start_slot_date_selection(
        message=message,
        state=state,
        slot_service=slot_service,
        offer_ids=offer_ids,
    )


@router.callback_query(
    QuestionnaireStates.select_offer,
    F.data.startswith(OFFER_SELECT_CALLBACK_PREFIX),
)
async def callback_toggle_main_offer(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Toggle a main offer in multi-select mode."""
    await toggle_main_offer(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    )


@router.callback_query(
    QuestionnaireStates.select_offer,
    F.data == OFFER_SELECT_DONE_CALLBACK,
)
async def callback_main_offers_done(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
    slot_service: SlotService,
) -> None:
    """Confirm main offers selection and continue questionnaire."""
    selected_text = await finish_main_offers_or_alert(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    )
    if selected_text is None or not isinstance(callback.message, Message):
        return

    data = await state.get_data()
    # Editing offers from confirmation keeps the previous slot: skip extras re-ask.
    if _has_client_profile(data) and data.get("selected_slot_at"):
        await callback.message.edit_text(
            QUESTIONNAIRE_SELECTED_PREFIX.format(selected_text=selected_text),
        )
        await _continue_after_services_change(
            message=callback.message,
            state=state,
            slot_service=slot_service,
            questionnaire_service=questionnaire_service,
        )
        return

    await prompt_extra_needed(
        message=callback.message,
        state=state,
        selected_text=selected_text,
        extra_needed_state=QuestionnaireStates.ask_extra_needed,
    )


@router.callback_query(
    QuestionnaireStates.ask_extra_needed,
    F.data.startswith(EXTRA_NEEDED_CALLBACK_PREFIX),
)
async def callback_extra_needed(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
    slot_service: SlotService,
) -> None:
    """Handle whether the user needs extra services."""

    async def on_continue(message: Message, state: FSMContext) -> None:
        await _continue_after_services_change(
            message=message,
            state=state,
            slot_service=slot_service,
            questionnaire_service=questionnaire_service,
        )

    await handle_extra_needed(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
        extra_select_state=QuestionnaireStates.select_extra_offer,
        on_continue=on_continue,
    )


@router.callback_query(
    QuestionnaireStates.select_extra_offer,
    F.data.startswith(EXTRA_OFFER_SELECT_CALLBACK_PREFIX),
)
async def callback_toggle_extra_offer(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Toggle an extra offer in multi-select mode."""
    await toggle_extra_offer(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    )


@router.callback_query(
    QuestionnaireStates.select_extra_offer,
    F.data == EXTRA_OFFER_SELECT_DONE_CALLBACK,
)
async def callback_extra_offers_done(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
    slot_service: SlotService,
) -> None:
    """Confirm extra offers selection and continue to date picker."""
    if not await finish_extra_offers_or_alert(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    ):
        return

    if not isinstance(callback.message, Message):
        return

    await _continue_after_services_change(
        message=callback.message,
        state=state,
        slot_service=slot_service,
        questionnaire_service=questionnaire_service,
    )


@router.callback_query(
    QuestionnaireStates.select_date,
    F.data.startswith(SLOT_DATE_PAGE_CALLBACK_PREFIX),
)
async def callback_slot_date_page(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Paginate available booking dates."""
    raw_page = (callback.data or "").removeprefix(SLOT_DATE_PAGE_CALLBACK_PREFIX)
    try:
        page = int(raw_page)
    except ValueError:
        await callback.answer(INVALID_PAGE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return

    data = await state.get_data()
    await start_slot_date_selection(
        message=callback.message,
        state=state,
        slot_service=slot_service,
        offer_ids=collect_selected_offer_ids(data),
        page=max(page, 0),
    )


@router.callback_query(
    QuestionnaireStates.select_date,
    F.data.startswith(SLOT_DATE_CALLBACK_PREFIX),
)
async def callback_slot_date(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Handle selected booking date and show time slots."""
    raw_day = (callback.data or "").removeprefix(SLOT_DATE_CALLBACK_PREFIX)
    try:
        selected_day = date.fromisoformat(raw_day)
    except ValueError:
        await callback.answer(INVALID_DATE_ALERT, show_alert=True)
        return

    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    data = await state.get_data()
    shown = await show_slot_times_for_day(
        message=callback.message,
        state=state,
        slot_service=slot_service,
        day=selected_day,
        offer_ids=collect_selected_offer_ids(data),
        time_state=QuestionnaireStates.select_time,
    )
    if shown:
        await callback.answer()
    else:
        await callback.answer(QUESTIONNAIRE_NO_SLOTS_FOR_DAY_TEXT, show_alert=True)


@router.callback_query(
    QuestionnaireStates.select_time,
    F.data.startswith(SLOT_TIME_CALLBACK_PREFIX),
)
async def callback_slot_time(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Store selected slot in FSM; ask name or return to confirmation."""
    raw_payload = (callback.data or "").removeprefix(SLOT_TIME_CALLBACK_PREFIX)
    try:
        selected_slot = parse_slot_time_payload(raw_payload)
    except (ValueError, IndexError):
        await callback.answer(INVALID_TIME_ALERT, show_alert=True)
        return

    data = await state.get_data()
    offer_ids = collect_selected_offer_ids(data)
    day = selected_slot.date()
    available = await slot_service.list_slots_for_day(day=day, offer_ids=offer_ids)
    if selected_slot not in available:
        await callback.answer(SLOT_TAKEN_ALERT, show_alert=True)
        return

    duration = await slot_service.calculate_visit_duration_minutes(offer_ids)
    await state.update_data(
        selected_slot_at=selected_slot.isoformat(),
        selected_duration_minutes=duration,
    )
    await callback.answer()

    if not isinstance(callback.message, Message):
        return

    local_tz = ZoneInfo(settings.scheduler.timezone)
    local_slot = selected_slot.astimezone(local_tz)
    slot_text = QUESTIONNAIRE_SELECTED_TIME.format(
        slot=local_slot.strftime("%d.%m.%Y %H:%M"),
        duration=duration,
    )

    if _has_client_profile(data):
        await callback.message.edit_text(slot_text)
        await _show_confirmation(
            message=callback.message,
            state=state,
            questionnaire_service=questionnaire_service,
        )
        return

    await state.set_state(QuestionnaireStates.enter_name)
    await callback.message.edit_text(
        f"{slot_text}\n\n{QUESTIONNAIRE_NAME_PROMPT}",
    )


@router.message(QuestionnaireStates.enter_name, F.text)
async def process_client_name(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    """Validate client name and ask for phone number."""
    try:
        name = user_service.parse_name(message.text or "")
    except InvalidUserValueError:
        await message.answer(QUESTIONNAIRE_NAME_INVALID)
        return

    await state.update_data(client_name=name)
    await state.set_state(QuestionnaireStates.enter_phone)
    await message.answer(QUESTIONNAIRE_NAME_ACCEPTED.format(name=name))
    await message.answer(
        QUESTIONNAIRE_PHONE_PROMPT,
        reply_markup=build_phone_request_keyboard(),
    )


async def _accept_client_phone(
    *,
    message: Message,
    state: FSMContext,
    phone: str,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Store phone in FSM, hide contact keyboard, and show confirmation."""
    await state.update_data(client_phone=phone)
    await message.answer(
        QUESTIONNAIRE_PHONE_ACCEPTED.format(phone=phone),
        reply_markup=ReplyKeyboardRemove(),
    )
    await _show_confirmation(
        message=message,
        state=state,
        questionnaire_service=questionnaire_service,
    )


@router.message(QuestionnaireStates.enter_phone, F.contact)
async def process_client_phone_contact(
    message: Message,
    state: FSMContext,
    user_service: UserService,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Accept shared Telegram contact as phone number."""
    contact = message.contact
    if contact is None or not contact.phone_number:
        await message.answer(QUESTIONNAIRE_PHONE_INVALID)
        return

    if message.from_user is not None and contact.user_id is not None and contact.user_id != message.from_user.id:
        await message.answer(QUESTIONNAIRE_PHONE_FOREIGN_CONTACT)
        return

    try:
        phone = user_service.parse_phone(contact.phone_number)
    except InvalidUserValueError:
        await message.answer(QUESTIONNAIRE_PHONE_INVALID)
        return

    await _accept_client_phone(
        message=message,
        state=state,
        phone=phone,
        questionnaire_service=questionnaire_service,
    )


@router.message(QuestionnaireStates.enter_phone, F.text)
async def process_client_phone_text(
    message: Message,
    state: FSMContext,
    user_service: UserService,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Accept manually typed phone number."""
    try:
        phone = user_service.parse_phone(message.text or "")
    except InvalidUserValueError:
        await message.answer(QUESTIONNAIRE_PHONE_INVALID)
        return

    await _accept_client_phone(
        message=message,
        state=state,
        phone=phone,
        questionnaire_service=questionnaire_service,
    )


@router.callback_query(
    QuestionnaireStates.confirm,
    F.data.startswith(QUESTIONNAIRE_CONFIRM_CALLBACK_PREFIX),
)
async def callback_confirm_questionnaire(
    callback: CallbackQuery,
    state: FSMContext,
    user_service: UserService,
    questionnaire_service: QuestionnaireService,
    slot_service: SlotService,
    appointment_service: AppointmentService,
    admin_notify_service: AdminNotifyService,
) -> None:
    """Confirm or restart questionnaire; persist booking only on yes."""
    choice = (callback.data or "").removeprefix(QUESTIONNAIRE_CONFIRM_CALLBACK_PREFIX)
    if choice not in {QUESTIONNAIRE_CONFIRM_YES, QUESTIONNAIRE_CONFIRM_NO}:
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return

    if choice == QUESTIONNAIRE_CONFIRM_NO:
        await state.set_state(QuestionnaireStates.edit_choice)
        await callback.message.edit_text(
            QUESTIONNAIRE_EDIT_PROMPT,
            reply_markup=build_edit_choice_keyboard(),
        )
        return

    if callback.from_user is None:
        await callback.message.answer(QUESTIONNAIRE_CONFIRM_INCOMPLETE)
        await state.clear()
        return

    data = await state.get_data()
    name = data.get("client_name")
    phone = data.get("client_phone")
    slot_raw = data.get("selected_slot_at")
    if not name or not phone or not slot_raw:
        await callback.message.answer(QUESTIONNAIRE_CONFIRM_INCOMPLETE)
        await state.clear()
        return

    offer_ids = collect_selected_offer_ids(data)
    selected_slot = datetime.fromisoformat(slot_raw)
    available = await slot_service.list_slots_for_day(
        day=selected_slot.date(),
        offer_ids=offer_ids,
    )
    if selected_slot not in available:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer(QUESTIONNAIRE_CONFIRM_SLOT_TAKEN)
        await start_slot_date_selection(
            message=callback.message,
            state=state,
            slot_service=slot_service,
            offer_ids=offer_ids,
        )
        return

    user = await user_service.get_or_create_from_telegram(
        telegram_id=callback.from_user.id,
        username=callback.from_user.username,
    )
    await user_service.update_profile(user, name=name, phone=phone)

    main_offers = await questionnaire_service.resolve_selected_offers(
        list(data.get("selected_offer_ids") or []),
    )
    extra_ids = list(data.get("selected_extra_offer_ids") or [])
    extra_offers = await questionnaire_service.resolve_selected_extra_offers(extra_ids) if extra_ids else []
    appointment = await appointment_service.create_appointment(
        user_id=user.id,
        scheduled_at=selected_slot,
        offers=[*main_offers, *extra_offers],
    )
    await admin_notify_service.notify_appointment(
        kind=AppointmentNotifyKind.CREATED,
        appointment=appointment,
        user=user,
    )

    local_slot = selected_slot.astimezone(ZoneInfo(settings.scheduler.timezone))
    await state.clear()
    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(
        QUESTIONNAIRE_CONFIRM_SUCCESS.format(
            slot=local_slot.strftime("%d.%m.%Y %H:%M"),
        ),
    )
    await show_client_menu(callback.message)


@router.callback_query(
    QuestionnaireStates.edit_choice,
    F.data.startswith(QUESTIONNAIRE_EDIT_CALLBACK_PREFIX),
)
async def callback_edit_choice(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
    slot_service: SlotService,
) -> None:
    """Route user to the selected questionnaire section for editing."""
    choice = (callback.data or "").removeprefix(QUESTIONNAIRE_EDIT_CALLBACK_PREFIX)
    if choice not in {
        QUESTIONNAIRE_EDIT_TIME,
        QUESTIONNAIRE_EDIT_OFFERS,
        QUESTIONNAIRE_EDIT_EXTRAS,
    }:
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return

    if not isinstance(callback.message, Message):
        await callback.answer()
        return

    data = await state.get_data()

    if choice == QUESTIONNAIRE_EDIT_EXTRAS:
        extra_offers = await questionnaire_service.list_available_extra_offers()
        if not extra_offers:
            await callback.answer(QUESTIONNAIRE_NO_EXTRA_OFFERS_TEXT, show_alert=True)
            return

    await callback.answer()

    if choice == QUESTIONNAIRE_EDIT_TIME:
        await _clear_slot_selection(state)
        await start_slot_date_selection(
            message=callback.message,
            state=state,
            slot_service=slot_service,
            offer_ids=collect_selected_offer_ids(data),
        )
        return

    if choice == QUESTIONNAIRE_EDIT_OFFERS:
        offers = await questionnaire_service.list_available_offers()
        if not offers:
            await callback.message.edit_text(QUESTIONNAIRE_NO_OFFERS_TEXT)
            return

        selected_ids = list(data.get("selected_offer_ids") or [])
        await state.set_state(QuestionnaireStates.select_offer)
        await callback.message.edit_text(
            QUESTIONNAIRE_OFFER_PROMPT,
            reply_markup=build_offer_choice_keyboard(offers, selected_ids),
        )
        return

    await state.set_state(QuestionnaireStates.ask_extra_needed)
    await callback.message.edit_text(
        QUESTIONNAIRE_EXTRA_NEEDED_PROMPT,
        reply_markup=build_extra_needed_keyboard(),
    )
