from datetime import date, datetime
from zoneinfo import ZoneInfo

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.bot.callbacks.parsers import parse_int_suffix
from app.bot.filters.admin import IsAdmin
from app.bot.flows.admin_appointments import show_appointments_menu
from app.bot.flows.admin_booking import (
    clear_admin_booking_slot,
    continue_admin_booking_after_services,
    show_admin_booking_confirmation,
    show_admin_booking_offers,
)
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
    build_edit_choice_keyboard,
    build_extra_needed_keyboard,
    build_offer_choice_keyboard,
)
from app.bot.states.admin_booking import AdminBookingStates
from app.core.constants import (
    ADMIN_BOOKING_INCOMPLETE,
    ADMIN_BOOKING_NAME_ACCEPTED,
    ADMIN_BOOKING_NAME_INVALID,
    ADMIN_BOOKING_NOTES_ACCEPTED,
    ADMIN_BOOKING_NOTES_INVALID,
    ADMIN_BOOKING_NOTES_PROMPT,
    ADMIN_BOOKING_NOTES_REQUIRED,
    ADMIN_BOOKING_NOTES_SKIPPED,
    ADMIN_BOOKING_PHONE_ACCEPTED,
    ADMIN_BOOKING_PHONE_INVALID,
    ADMIN_BOOKING_PHONE_PROMPT,
    ADMIN_BOOKING_PHONE_SKIPPED,
    ADMIN_BOOKING_SUCCESS,
    EXTRA_NEEDED_CALLBACK_PREFIX,
    EXTRA_OFFER_SELECT_CALLBACK_PREFIX,
    EXTRA_OFFER_SELECT_DONE_CALLBACK,
    INVALID_CHOICE_ALERT,
    INVALID_DATE_ALERT,
    INVALID_PAGE_ALERT,
    INVALID_TIME_ALERT,
    OFFER_SELECT_CALLBACK_PREFIX,
    OFFER_SELECT_DONE_CALLBACK,
    QUESTIONNAIRE_CONFIRM_CALLBACK_PREFIX,
    QUESTIONNAIRE_CONFIRM_NO,
    QUESTIONNAIRE_CONFIRM_SLOT_TAKEN,
    QUESTIONNAIRE_CONFIRM_YES,
    QUESTIONNAIRE_EDIT_CALLBACK_PREFIX,
    QUESTIONNAIRE_EDIT_EXTRAS,
    QUESTIONNAIRE_EDIT_OFFERS,
    QUESTIONNAIRE_EDIT_PROMPT,
    QUESTIONNAIRE_EDIT_TIME,
    QUESTIONNAIRE_EXTRA_NEEDED_PROMPT,
    QUESTIONNAIRE_NO_EXTRA_OFFERS_TEXT,
    QUESTIONNAIRE_NO_OFFERS_TEXT,
    QUESTIONNAIRE_NO_SLOTS_FOR_DAY_TEXT,
    QUESTIONNAIRE_OFFER_PROMPT,
    QUESTIONNAIRE_SELECTED_PREFIX,
    QUESTIONNAIRE_SELECTED_TIME,
    SLOT_DATE_CALLBACK_PREFIX,
    SLOT_DATE_PAGE_CALLBACK_PREFIX,
    SLOT_TAKEN_ALERT,
    SLOT_TIME_CALLBACK_PREFIX,
)
from app.core.settings import settings
from app.exceptions.user import InvalidUserValueError
from app.services.appointments import AppointmentService
from app.services.notifications import AdminNotifyService, AppointmentNotifyKind
from app.services.questionnaire import QuestionnaireService
from app.services.slots import SlotService
from app.services.users import UserService


router = Router(name="admin_booking")
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


@router.message(AdminBookingStates.enter_name, F.text)
async def process_client_name(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    """Validate client name and ask for phone."""
    try:
        name = user_service.parse_name(message.text or "")
    except InvalidUserValueError:
        await message.answer(ADMIN_BOOKING_NAME_INVALID)
        return

    await state.update_data(client_name=name)
    await state.set_state(AdminBookingStates.enter_phone)
    await message.answer(ADMIN_BOOKING_NAME_ACCEPTED.format(name=name))
    await message.answer(ADMIN_BOOKING_PHONE_PROMPT)


@router.message(AdminBookingStates.enter_phone, F.text)
async def process_client_phone(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    """Validate optional client phone and ask for notes."""
    try:
        phone = user_service.parse_optional_phone(message.text or "")
    except InvalidUserValueError:
        await message.answer(ADMIN_BOOKING_PHONE_INVALID)
        return

    await state.update_data(client_phone=phone)
    if phone:
        await message.answer(ADMIN_BOOKING_PHONE_ACCEPTED.format(phone=phone))
    else:
        await message.answer(ADMIN_BOOKING_PHONE_SKIPPED)
    await state.set_state(AdminBookingStates.enter_notes)
    await message.answer(ADMIN_BOOKING_NOTES_PROMPT)


@router.message(AdminBookingStates.enter_notes, F.text)
async def process_client_notes(
    message: Message,
    state: FSMContext,
    user_service: UserService,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Validate optional notes; require phone or notes before continuing."""
    data = await state.get_data()
    phone = data.get("client_phone")
    try:
        notes = user_service.parse_optional_notes(message.text or "")
    except InvalidUserValueError:
        await message.answer(ADMIN_BOOKING_NOTES_INVALID)
        return

    if not phone and not notes:
        await message.answer(ADMIN_BOOKING_NOTES_REQUIRED)
        return

    await state.update_data(client_notes=notes)
    if notes:
        await message.answer(ADMIN_BOOKING_NOTES_ACCEPTED.format(notes=notes))
    else:
        await message.answer(ADMIN_BOOKING_NOTES_SKIPPED)
    await show_admin_booking_offers(
        message=message,
        state=state,
        questionnaire_service=questionnaire_service,
    )


@router.callback_query(
    AdminBookingStates.select_offer,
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
    AdminBookingStates.select_offer,
    F.data == OFFER_SELECT_DONE_CALLBACK,
)
async def callback_main_offers_done(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
    slot_service: SlotService,
) -> None:
    """Confirm main offers and continue to extras or slot check."""
    selected_text = await finish_main_offers_or_alert(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    )
    if selected_text is None or not isinstance(callback.message, Message):
        return

    data = await state.get_data()
    if data.get("selected_slot_at"):
        await callback.message.edit_text(
            QUESTIONNAIRE_SELECTED_PREFIX.format(selected_text=selected_text),
        )
        await continue_admin_booking_after_services(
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
        extra_needed_state=AdminBookingStates.ask_extra_needed,
    )


@router.callback_query(
    AdminBookingStates.ask_extra_needed,
    F.data.startswith(EXTRA_NEEDED_CALLBACK_PREFIX),
)
async def callback_extra_needed(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
    slot_service: SlotService,
) -> None:
    """Handle whether extras are needed."""

    async def on_continue(message: Message, state: FSMContext) -> None:
        await continue_admin_booking_after_services(
            message=message,
            state=state,
            slot_service=slot_service,
            questionnaire_service=questionnaire_service,
        )

    await handle_extra_needed(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
        extra_select_state=AdminBookingStates.select_extra_offer,
        on_continue=on_continue,
    )


@router.callback_query(
    AdminBookingStates.select_extra_offer,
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
    AdminBookingStates.select_extra_offer,
    F.data == EXTRA_OFFER_SELECT_DONE_CALLBACK,
)
async def callback_extra_offers_done(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
    slot_service: SlotService,
) -> None:
    """Confirm extras and continue to date picker / confirmation."""
    if not await finish_extra_offers_or_alert(
        callback=callback,
        state=state,
        questionnaire_service=questionnaire_service,
    ):
        return

    if not isinstance(callback.message, Message):
        return

    await continue_admin_booking_after_services(
        message=callback.message,
        state=state,
        slot_service=slot_service,
        questionnaire_service=questionnaire_service,
    )


@router.callback_query(
    AdminBookingStates.select_date,
    F.data.startswith(SLOT_DATE_PAGE_CALLBACK_PREFIX),
)
async def callback_slot_date_page(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Paginate available booking dates."""
    try:
        page = parse_int_suffix(
            callback.data or "",
            prefix=SLOT_DATE_PAGE_CALLBACK_PREFIX,
        )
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
        date_state=AdminBookingStates.select_date,
    )


@router.callback_query(
    AdminBookingStates.select_date,
    F.data.startswith(SLOT_DATE_CALLBACK_PREFIX),
)
async def callback_slot_date(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
) -> None:
    """Show times for the selected date."""
    try:
        selected_day = date.fromisoformat(
            (callback.data or "").removeprefix(SLOT_DATE_CALLBACK_PREFIX),
        )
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
        time_state=AdminBookingStates.select_time,
        date_state=AdminBookingStates.select_date,
    )
    if shown:
        await callback.answer()
    else:
        await callback.answer(QUESTIONNAIRE_NO_SLOTS_FOR_DAY_TEXT, show_alert=True)


@router.callback_query(
    AdminBookingStates.select_time,
    F.data.startswith(SLOT_TIME_CALLBACK_PREFIX),
)
async def callback_slot_time(
    callback: CallbackQuery,
    state: FSMContext,
    slot_service: SlotService,
    questionnaire_service: QuestionnaireService,
) -> None:
    """Store selected slot and show confirmation."""
    try:
        selected_slot = parse_slot_time_payload(
            (callback.data or "").removeprefix(SLOT_TIME_CALLBACK_PREFIX),
        )
    except (ValueError, IndexError):
        await callback.answer(INVALID_TIME_ALERT, show_alert=True)
        return

    data = await state.get_data()
    offer_ids = collect_selected_offer_ids(data)
    available = await slot_service.list_slots_for_day(
        day=selected_slot.date(),
        offer_ids=offer_ids,
    )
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

    local_slot = selected_slot.astimezone(ZoneInfo(settings.scheduler.timezone))
    await callback.message.edit_text(
        QUESTIONNAIRE_SELECTED_TIME.format(
            slot=local_slot.strftime("%d.%m.%Y %H:%M"),
            duration=duration,
        ),
    )
    await show_admin_booking_confirmation(
        message=callback.message,
        state=state,
        questionnaire_service=questionnaire_service,
    )


@router.callback_query(
    AdminBookingStates.confirm,
    F.data.startswith(QUESTIONNAIRE_CONFIRM_CALLBACK_PREFIX),
)
async def callback_confirm_booking(
    callback: CallbackQuery,
    state: FSMContext,
    user_service: UserService,
    questionnaire_service: QuestionnaireService,
    slot_service: SlotService,
    appointment_service: AppointmentService,
    admin_notify_service: AdminNotifyService,
) -> None:
    """Confirm booking or open edit menu."""
    choice = (callback.data or "").removeprefix(QUESTIONNAIRE_CONFIRM_CALLBACK_PREFIX)
    if choice not in {QUESTIONNAIRE_CONFIRM_YES, QUESTIONNAIRE_CONFIRM_NO}:
        await callback.answer(INVALID_CHOICE_ALERT, show_alert=True)
        return

    await callback.answer()
    if not isinstance(callback.message, Message):
        return

    if choice == QUESTIONNAIRE_CONFIRM_NO:
        await state.set_state(AdminBookingStates.edit_choice)
        await callback.message.edit_text(
            QUESTIONNAIRE_EDIT_PROMPT,
            reply_markup=build_edit_choice_keyboard(),
        )
        return

    data = await state.get_data()
    name = data.get("client_name")
    phone = data.get("client_phone")
    notes = data.get("client_notes")
    slot_raw = data.get("selected_slot_at")
    if not name or (not phone and not notes) or not slot_raw:
        await callback.message.answer(ADMIN_BOOKING_INCOMPLETE)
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
            date_state=AdminBookingStates.select_date,
        )
        return

    user = await user_service.get_or_create_walk_in(
        name=name,
        phone=phone,
        notes=notes,
    )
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
        ADMIN_BOOKING_SUCCESS.format(
            slot=local_slot.strftime("%d.%m.%Y %H:%M"),
        ),
    )
    await show_appointments_menu(callback.message, state=state)


@router.callback_query(
    AdminBookingStates.edit_choice,
    F.data.startswith(QUESTIONNAIRE_EDIT_CALLBACK_PREFIX),
)
async def callback_edit_choice(
    callback: CallbackQuery,
    state: FSMContext,
    questionnaire_service: QuestionnaireService,
    slot_service: SlotService,
) -> None:
    """Route admin to the selected section for editing."""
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
        await clear_admin_booking_slot(state)
        await start_slot_date_selection(
            message=callback.message,
            state=state,
            slot_service=slot_service,
            offer_ids=collect_selected_offer_ids(data),
            date_state=AdminBookingStates.select_date,
        )
        return

    if choice == QUESTIONNAIRE_EDIT_OFFERS:
        offers = await questionnaire_service.list_available_offers()
        if not offers:
            await callback.message.edit_text(QUESTIONNAIRE_NO_OFFERS_TEXT)
            return
        selected_ids = list(data.get("selected_offer_ids") or [])
        await state.set_state(AdminBookingStates.select_offer)
        await callback.message.edit_text(
            QUESTIONNAIRE_OFFER_PROMPT,
            reply_markup=build_offer_choice_keyboard(offers, selected_ids),
        )
        return

    await state.set_state(AdminBookingStates.ask_extra_needed)
    await callback.message.edit_text(
        QUESTIONNAIRE_EXTRA_NEEDED_PROMPT,
        reply_markup=build_extra_needed_keyboard(),
    )
